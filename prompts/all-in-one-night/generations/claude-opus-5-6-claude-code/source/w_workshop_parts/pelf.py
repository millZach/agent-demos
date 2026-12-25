"""the elves: meshes in real metres (0.1 of that in the globe), feet at 0, looking to -y. Arms and legs are solved from where hands and feet have to be"""
from pl import *
L1, L2, LT, LS, AH = .150, .150, .155, .150, .045            # upper arm, forearm, thigh, shin, ankle height
SHX, SHZ, WZ, HPX, HPZ, NK, HB = .118, .600, .400, .060, .345, .655, A(0, .030, .385)      # shoulders, waist, hips, neck, bend of the hat
TA = [A(0, 0, 0), A(.030, .062, .018), A(.052, .108, -.028)]                # first piece of the hanging hat
def C_(c): return A(*c)
def lat(P, K): z = P[:, 2]; return np.interp(z, K[0], K[1]), np.interp(z, K[0], K[2])
HK = ([.27, .30, .345, .385, .43], [.152, .147, .130, .116, .110], [.130, .126, .110, .096, .092]); CK = ([-.03, .03, .10, .17, .215, .245, .29], [.109, .110, .118, .113, .088, .058, .050], [.091, .093, .098, .090, .072, .054, .048])
def shell(P, K, seed, fl=0.0, n=8): rx, ry = lat(P, K); th = np.arctan2(P[:, 1] / ry, P[:, 0] / rx); k = np.hypot(P[:, 0] / rx, P[:, 1] / ry); t = ss(.415, .285, P[:, 2]) if fl else 0; w = 1 + fl * t * np.cos(n * th + seed + 1.6 * vn(P * [1, 1, .3], 7, seed)); return (k - w) * np.minimum(rx, ry)
def strands(P, f, seed, st=(1, 1, .22)): return vn(P * st, f, seed) * .6 + vn(P * st, f * 2.1, seed + 1) * .4
def hips(c, seed):
    g = Acc(); H_ = .0068; f = lambda P: np.maximum(np.maximum(shell(P, HK, seed, .085) - .006 * creases(P, seed), P[:, 2] - .425), .284 - P[:, 2]); g.add(sdf(f, (-.19, -.17, .26), (.19, .17, .44), H_), c["coat"], "p cloth")
    th = np.linspace(0, 2 * np.pi, 72, endpoint=False); q = np.stack([.147 * np.cos(th), .126 * np.sin(th), 0 * th + .293], 1); w = 1 + .085 * np.cos(8 * th + seed + 1.6 * vn(q * [1, 1, .3], 7, seed)); ring = tube_(q * np.stack([w, w, 0 * w + 1], 1), .0200 + .003 * vn(q, 40, seed), 9, True); g.add(ring, c["trim"], "p fur"); g.fur(ring, 1500, .024, .0032, c["trim"], seed)
    V, F = lathe_([(1.02, -.022), (1.10, -.021), (1.115, -.015), (1.115, .015), (1.10, .021), (1.02, .022)], 40, None, (0, 0, .408)); g.add((V * [.113, .094, 1], F), c.get("belt", (.075, .034, .016)), "p leather"); y = -.107
    [g.add(box_(s, o, None, .2), (.92, .60, .20), "p metal", False) for s, o in (((.064, .010, .010), (0, y, .428)), ((.064, .010, .010), (0, y, .388)), ((.010, .010, .050), (-.027, y, .408)), ((.010, .010, .050), (.027, y, .408)), ((.007, .008, .040), (.004, y - .002, .408)))]
    if c.get("pouch"): g.add(sdf(lambda P: bx(P, (.118, .055, .372), (.050, .062, .072), .016, Rz(.45)) + .003 * creases(P, 9), (.05, -.02, .30), (.18, .13, .44), .0065), (.22, .11, .05), "p leather"); g.add(ball_(.007, (.146, .070, .368), 10, 6), (.9, .6, .2), "p metal")
    if c.get("apron"): g.add(sdf(lambda P: np.maximum(np.maximum(np.abs(shell(P, HK, seed, .085) - .012) - .0055, np.maximum(np.abs(P[:, 0]) - .100 - .1 * (.42 - P[:, 2]), P[:, 1] + .015)), np.maximum(P[:, 2] - .43, .262 - P[:, 2])), (-.17, -.18, .24), (.17, .02, .45), .0062), c["apron"], "p cloth")
    return g
def chest(c, seed):
    g = Acc(); pit = [A(s * .095, -.01, .15) for s in (-1, 1)]
    def body(P):
        d = shell(P, CK, seed)
        for s in (-1, 1): d = su(d, ell(P, (s * .100, 0, .196), (.064, .062, .058)), .045)
        pull = sum(np.exp(-(np.linalg.norm(P - q, axis=1) / .07) ** 2) for q in pit); return d - .013 * (creases(P, seed + 20, .85, (1, 1, .75)) - .25) * (.6 + .7 * pull)
    g.add(sdf(lambda P: np.maximum(np.maximum(body(P), P[:, 2] - .262), -.018 - P[:, 2]), (-.19, -.14, -.03), (.19, .14, .28), .0068), c["coat"], "p cloth"); fr = lambda z: -float(np.interp(z, CK[0], CK[2]))
    if c.get("apron"):
        g.add(sdf(lambda P: np.maximum(np.maximum(np.abs(shell(P, CK, seed) - .013) - .0055, np.maximum(np.abs(P[:, 0]) - .078, P[:, 1] + .02)), np.maximum(P[:, 2] - .165, -.02 - P[:, 2])), (-.12, -.15, -.03), (.12, .02, .19), .0062), c["apron"], "p cloth")
        for s in (-1, 1): K = [(s * .070, -.092, .150), (s * .078, -.055, .222), (s * .070, .010, .240), (s * .050, .072, .205), (0, .108, .130), (-s * .055, .104, .050), (-s * .082, .086, .0)]; g.add(tube_(spl(K, 26), .0105, 7, False, .55), .8 * C_(c["apron"]), "p cloth")
    else: [g.add(ball_(.0105, (0, fr(z) - .008, z), 10, 7), (.92, .60, .20), "p metal") for z in (.045, .095, .145)]; g.add(tube_(np.array([(.018, fr(z) - .001, z) for z in np.linspace(.0, .2, 12)]), .005, 6), .55 * C_(c["coat"]), "p cloth")
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False); q = np.stack([.066 * np.cos(t), .062 * np.sin(t) + .002, .242 + .010 * np.sin(t) + .004 * np.sin(3 * t + seed)], 1); sc_ = tube_(q, .030 + .004 * np.cos(5 * t + seed), 12, True); st = lambda P: np.where((np.sin(np.arctan2(P[:, 1], P[:, 0]) * 9) > .1)[:, None], C_(c["scarf"][0]), C_(c["scarf"][1])); g.add(sc_, st, "p wool")
    K = spl([(-.052, .055, .238), (-.066, .098, .200), (-.070, .116, .140), (-.060, .118, .070), (-.052, .116, .030)], 26); V, F = tube_(K, .026, 10, False, .38); sz = lambda P: np.where((np.sin(P[:, 2] * 150) > .1)[:, None], C_(c["scarf"][0]), C_(c["scarf"][1])); g.add((V, F), sz, "p wool"); [g.add(tube_([(x, .117, .032), (x + .002, .119, .004)], .0035, 5), C_(c["scarf"][i % 2]), "p wool") for i, x in enumerate(np.linspace(-.073, -.031, 6))]
    return g
def head(c, seed):
    g = Acc(); sk = C_(c.get("skin", (.74, .44, .29)))
    def f(P):
        d = ell(P, (0, -.004, .108), (.099, .100, .106)); d = su(d, cap(P, (0, 0, -.02), (0, 0, .06), .050, .055), .03); d = su(d, ell(P, (0, -.106, .092), (.0235, .024, .021)), .012)
        for s in (-1, 1): d = su(d, ell(P, (s * .046, -.080, .078), (.032, .026, .026)), .018); d = np.minimum(d, line(P, [(s * .092, .004, .098), (s * .130, .018, .112), (s * .168, .034, .134)], (.023, .017, .004), (1, 1, .9), .01))
        return d
    blush = lambda P: sk + np.exp(-(np.linalg.norm(P - [0, -.120, .092], axis=1) / .030) ** 2)[:, None] * A(.10, -.16, -.10) + sum(np.exp(-(np.linalg.norm(P - [s * .056, -.098, .078], axis=1) / .024) ** 2)[:, None] for s in (-1, 1)) * A(.08, -.12, -.08) + sum(np.exp(-(np.linalg.norm(P - [s * .165, .034, .132], axis=1) / .035) ** 2)[:, None] for s in (-1, 1)) * A(.06, -.10, -.06)
    g.add(sdf(f, (-.18, -.14, -.05), (.18, .11, .22), .0068), blush, "p skin"); [g.add(ball_(.0105, (s * .036, -.0935, .118), 10, 7), (.012, .010, .010), "p paint") for s in (-1, 1)]
    hc = C_(c["hair"]); hv = sdf(lambda P: np.maximum(np.minimum(ell(P, (0, .012, .118), (.110, .107, .104)), ell(P, (0, .042, .062), (.092, .064, .078))) - .010 * strands(P, 55, seed), -ell(P, (0, -.118, .095), (.083, .092, .115))), (-.14, -.11, -.04), (.14, .14, .24), .0062); g.add(hv, lambda P: hc * (1 + .45 * strands(P, 60, seed))[:, None], "p wool"); g.fur(hv, 900, .034, .0030, hc, seed, .9, "p wool", lambda P: (P[:, 2] < .13) * (P[:, 1] > -.05) + .02)
    if c.get("braids"): [g.add(tube_(spl([(s * .085, .055, .06), (s * .112, .070, .0), (s * .118, .078, -.07), (s * .110, .080, -.13)], 44), .0165 * (1 + .28 * np.abs(np.sin(np.linspace(0, 9 * np.pi, 44)))) * np.linspace(1, .72, 44), 10), lambda P: hc * (1 + .5 * strands(P, 60, seed, (1, 1, .7)))[:, None], "p wool") for s in (-1, 1)]; [g.add(ball_(.019, (s * .110, .080, -.118), 10, 7), c["scarf"][0], "p cloth") for s in (-1, 1)]
    if c.get("beard"):
        bc = C_(c["beard"]); bv = sdf(lambda P: np.maximum(su(ell(P, (0, -.072, .040), (.082, .052, .062)), line(P, [(0, -.088, .02), (.004, -.112, -.045), (.012, -.112, -.105)], (.062, .046, .010), (1, 1.25, 1), .02), .03) - .013 * strands(P, 42, seed + 4), -ell(P, (0, -.106, .100), (.034, .060, .030))), (-.12, -.18, -.15), (.12, .02, .12), .0062); g.add(bv, lambda P: bc * (1 + .30 * strands(P, 48, seed))[:, None], "p wool"); g.fur(bv, 1100, .036, .0028, bc, seed + 1, 1.2, "p wool", lambda P: (P[:, 1] < -.03) + .02, .3)
        [g.add(tube_(spl([(s * .008, -.122, .066), (s * .040, -.126, .058), (s * .072, -.108, .070)], 16), .0135 * np.sin(np.linspace(.5, np.pi, 16)) + .002, 8), bc * 1.08, "p wool") for s in (-1, 1)]
    else: g.add(tube_(spl([(-.026, -.098, .056), (0, -.105, .049), (.026, -.098, .056)], 12), .0035, 6), (.34, .07, .05), "p skin")
    # the hat: felt with rings of folds, brim of fur, low over the brow
    hat = C_(c["hat"]); cut = lambda P: .160 + .13 * P[:, 1] - P[:, 2]; g.add(sdf(lambda P: np.maximum(cap(P, (0, .004, .182), HB, .1185, .050, (.013, .060), seed + 3) - .010 * (creases(P, seed + 6, 1, (1, 1, 1.4)) - .25), cut(P)), (-.16, -.15, .12), (.16, .17, .46), .0068), hat, "p cloth")
    t = np.linspace(0, 2 * np.pi, 60, endpoint=False); q = np.stack([.1135 * np.cos(t), .004 + .1125 * np.sin(t), .166 + .0146 * np.sin(t)], 1); br = tube_(q, .0255 + .003 * vn(q, 40, seed), 11, True); g.add(br, c["trim"], "p fur"); g.fur(br, 1700, .026, .0032, c["trim"], seed + 2)
    if c.get("sprig"): s = c["sprig"]; [g.add(tube_([(s * .100, -.050, .200), (s * (.112 + .02 * math.cos(a)), -.058 - .025 * math.sin(a), .222 + .034 * math.cos(a * 1.7))], (.010, .002), 6, False, .4), (.03, .16, .05), "p paint") for a in (0, 1.6, 3.4)]; [g.add(ball_(.0088, (s * .113 + dx, -.062, .204 + dz), 10, 7), (.62, .02, .015), "p paint") for dx, dz in ((0, 0), (.010, .012), (-.004, .015))]
    return g
def hat_a(c, seed, side): g = Acc(); P_ = [p * [side, 1, 1] for p in TA]; g.add(sdf(lambda P: np.minimum(cap(P, P_[0], P_[1], .050, .042, (.010, .045), seed), cap(P, P_[1], P_[2], .042, .034, (.009, .040), seed + 1)), (-.12, -.07, -.08), (.12, .16, .09), .0065), c["hat"], "p cloth"); return g
def hat_b(c, seed, side):
    g = Acc(); K = [A(0, 0, 0), A(side * .012, .028, -.058), A(side * .012, .034, -.130)]; g.add(sdf(lambda P: np.minimum(cap(P, K[0], K[1], .034, .027, (.008, .040), seed), cap(P, K[1], K[2], .027, .017, (.006, .034), seed + 1)), (-.07, -.05, -.17), (.07, .09, .05), .0060), c["hat"], "p cloth"); pp = K[2] + [0, 0, -.026]
    if c.get("bell"): g.add(lathe_([(0, .024), (.012, .022), (.022, .008), (.026, -.010), (.030, -.018), (.026, -.020), (0, -.014)][::-1], 20, None, pp), (.95, .62, .20), "p metal"); g.add(ball_(.0085, pp + [0, 0, -.020], 10, 7), (.5, .3, .1), "p metal")
    else: b = ball_(.031, pp, 18, 12); g.add(b, c["trim"], "p fur"); g.fur(b, 900, .026, .0032, c["trim"], seed + 5)
    return g
def upper(c, seed): g = Acc(); return g.add(sdf(lambda P: cap(P, (0, 0, 0), (L1, 0, 0), .0530, .0465, (.010, .040), seed) - .012 * (creases(P, seed, 1, (.8, 1.2, 1.2)) - .28), (-.08, -.08, -.08), (L1 + .07, .08, .08), .0062), c["coat"], "p cloth")
def fore(c, seed):
    g = Acc(); g.add(sdf(lambda P: np.minimum(cap(P, (0, 0, 0), (L2 - .030, 0, 0), .0465, .0400, (.010, .034), seed) - .011 * (creases(P, seed, 1, (.8, 1.2, 1.2)) - .28), 9), (-.075, -.075, -.075), (L2 + .04, .075, .075), .0062), c["coat"], "p cloth"); t = np.linspace(0, 2 * np.pi, 30, endpoint=False); q = np.stack([0 * t + L2 - .020, .0370 * np.cos(t), .0370 * np.sin(t)], 1); r = tube_(q, .0185 + .002 * vn(q, 60, seed), 9, True); g.add(r, c["trim"], "p fur"); return g.fur(r, 650, .020, .0030, c["trim"], seed)
def hand(c, rb=.02, ts=1, flat=False, tool=None):
    """mitten; the bar runs along y through GC(rb). ts: side of the thumb. x forward, z out of the back of the hand"""
    g = Acc(); Cc = GC(rb); ro = rb + .0205; arc = lambda a, b, n: [Cc + ro * A(math.sin(p), 0, math.cos(p)) for p in np.linspace(a, b, n)]
    def f(P):
        d = su(bx(P, (.036, 0, 0), (.080, .078, .042), .020), cap(P, (-.030, 0, 0), (.010, 0, 0), .031, .032), .02); q = P.copy(); q[:, 1] = np.maximum(np.abs(q[:, 1]) - .021, 0)
        if flat: return np.minimum(su(d, line(q, [(.060, 0, 0), (.105, 0, -.004), (.140, 0, -.010)], (.0200, .0185, .0145)), .014), su(d, line(P, [(.015, ts * .032, -.004), (.050, ts * .062, -.006), (.078, ts * .066, -.008)], (.017, .0155, .0135)), .012))
        d = su(d, line(q, arc(.25, 3.15, 9), [.0178] * 9), .012); t = P.copy(); t[:, 1] -= ts * .024; return np.minimum(d, su(d, line(t, [(.018, 0, -.004)] + arc(-.75, -2.0, 4), [.0165, .0155, .0150, .0145, .0135]), .008))
    g.add(sdf(f, (-.07, -.09, -.13), (.17, .09, .05), .0052), lambda P: C_(c["mitt"]) * (1 + .12 * np.sin(P[:, 0] * 420))[:, None], "p wool")
    if tool: tool(g, Cc, ts)
    return g
def GC(rb): return A(.060, 0, -(rb + .0210))
def thigh(c, seed): return Acc().add(sdf(lambda P: cap(P, (0, 0, 0), (LT, 0, 0), .0580, .0500, (.007, .046), seed) - .009 * (creases(P, seed, 1, (.8, 1.2, 1.2)) - .28), (-.08, -.085, -.085), (LT + .07, .085, .085), .0066), c["trou"], "p cloth")
def shin(c, seed):
    g = Acc(); g.add(sdf(lambda P: cap(P, (0, 0, 0), (.060, 0, 0), .0500, .0520, (.007, .036), seed) - .009 * (creases(P, seed, 1, (.8, 1.2, 1.2)) - .28), (-.075, -.08, -.08), (.13, .08, .08), .0066), c["trou"], "p cloth"); b = C_(c["boot"]); X = np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])      # lathe axis z -> +x
    V, F = lathe_([(.030, .062), (.0500, .060), (.0535, .066), (.0525, .082), (.0460, .084), (.0450, .105), (.0425, .125), (.0440, LS), (.030, LS + .012)], 26); w = 1 + .05 * vn(V, 30, seed); V = np.stack([V[:, 2], V[:, 0] * w, V[:, 1] * w], 1); g.add((V, F[:, ::-1]), lambda P: np.where((P[:, :1] < .083), b * 1.5, b), "p leather"); return g
def foot(c, seed):
    g = Acc(); b = C_(c["boot"]); f = lambda P: np.maximum(np.minimum(su(su(cap(P, (0, .022, -.016), (0, -.070, -.020), .040, .036, None, 0, (.96, 1, 1)), ell(P, (0, 0, 0), (.0445, .0445, .0445)), .025), line(P, [(0, -.070, -.018), (0, -.122, -.012), (0, -.150, .016), (0, -.140, .046)], (.033, .021, .013, .007), None, .012), .015) - .003 * creases(P, seed), 9), -.0375 - P[:, 2]); g.add(sdf(f, (-.06, -.18, -.06), (.06, .08, .07), .0060), b, "p leather")
    sole = [(.047 * math.cos(a) * (.88 if math.sin(a) < 0 else .92), (.070 * math.sin(a) + .004) if math.sin(a) > 0 else .112 * math.sin(a) + .004) for a in np.linspace(0, 2 * np.pi, 26, endpoint=False)]; V, F = extrude_(sole, .0085); g.add((np.stack([V[:, 0], V[:, 2], V[:, 1] - .0410], 1), F[:, ::-1]), (.035, .022, .014), "p leather", False); g.add(ball_(.012, (0, -.138, .055), 12, 8), (.95, .62, .20), "p metal"); return g
# ------------------------------------------------ the solver
def bones(a, b, pole): x = nz(b - a); z = nz(pole - x * np.sum(pole * x, 1, keepdims=True)); return np.stack([x, np.cross(z, x), z], -1)
def bn(a, b, n): x = nz(b - a); y = nz(n - x * np.sum(n * x, 1, keepdims=True)); return np.stack([x, y, np.cross(x, y)], -1)   # both bones of a limb turn with the plane they bend in: no twist when the elbow is sharp
def two(a, b, l1, l2, pole):
    """joint between a and b, and b pulled in when it is too far. pole: where the joint points to"""
    v = b - a; d = np.linalg.norm(v, axis=1); dl = np.clip(d, abs(l1 - l2) + .02, l1 + l2 - .0015); u = v / d[:, None]; e = a + u * dl[:, None]; c = (l1 ** 2 + dl ** 2 - l2 ** 2) / (2 * l1 * dl); p = nz(pole - u * np.sum(pole * u, 1, keepdims=True)); return a + u * (l1 * c)[:, None] + p * (l1 * np.sqrt(np.maximum(0, 1 - c * c)))[:, None], e, d - dl
mv = lambda R, v: np.einsum("nij,nj->ni", R, np.broadcast_to(v, (len(R), 3))); tm = lambda R, v: np.einsum("nji,nj->ni", R, np.broadcast_to(v, (len(R), 3)))
def lag(X, dt, tau):
    k = 1 - math.exp(-dt / tau); Y = X.copy()
    for i in range(1, len(X)): Y[i] = Y[i - 1] + (X[i] - Y[i - 1]) * k
    return Y
class Elf:
    """T seconds; root (n,3) globe metres; yaw, lean (about x), roll (about y) of the hips; chest and head: (n,3) angles nod, roll, turn"""
    def __init__(s, coll, num, look, T, root, yaw, lean=0, roll=0, chest_=(0, 0, 0), head_=(0, 0, 0), side=1, seed=0, k=1.0, al=1.0):
        s.T, s.n, s.num, s.c, s.seed, s.side = T, len(T), num, look, seed, side; s.col = bpy.data.collections.new(f"elf {num}"); coll.children.link(s.col); fu = lambda v: np.broadcast_to(np.asarray(v, float), s.n) + 0.0
        s.k = k; s.al = al; s.kc = SC * k; s.p = np.broadcast_to(np.asarray(root, float), (s.n, 3)) / s.kc; s.R = Rz(fu(yaw)) @ Ry(fu(roll)) @ Rx(fu(lean)); e = lambda q: Rz(fu(q[2])) @ Ry(fu(q[1])) @ Rx(fu(q[0])); s.Rc = e(chest_); s.Rh = s.Rc @ e(head_); s.pc = np.broadcast_to(A(0, 0, WZ), (s.n, 3)); s.ph = s.pc + mv(s.Rc, A(0, .004, NK - WZ)); s.parts = {}; s.gap = {}
        s.sh = [s.pc + mv(s.Rc, A(d * SHX, 0, SHZ - WZ)) for d in (-1, 1)]; s.free = []
    def world(s, X): return s.p + mv(s.R, X)
    def local(s, X): return tm(s.R, X - s.p)
    def set(s, name, g, R, p, scale=None): s.parts[name] = (g, R, p, scale)
    def grip(s, j, K, ax, back, rb, pole, tool=None, flip=1, extra=None):
        """hand j round a bar: K point on the bar, ax its direction (towards the thumb), back: where the back of the hand looks. All in elf space, real metres"""
        K, ax, back, pole = [np.broadcast_to(np.asarray(v, float), (s.n, 3)) for v in (K, ax, back, pole)]; ax = nz(ax); el = s.sh[j] + (K - s.sh[j]) * .5 + nz(pole) * .08
        for _ in range(9):
            h = nz(K - el); h = nz(h - ax * np.sum(h * ax, 1, keepdims=True) * 1.0); sg = np.sign(np.mean(np.sum(np.cross(h, ax) * back, 1))) or 1; b2 = nz(back - ax * np.sum(back * ax, 1, keepdims=True)); h2 = np.cross(ax * sg, b2); h = nz(h * .55 + h2 * .45); Rm = np.stack([h, ax * sg, np.cross(h, ax * sg)], -1); W = K - mv(Rm, GC(rb)); el, W2, gap = two(s.sh[j], W, L1 * s.al, L2 * s.al, pole)
        s.arm(j, el, W, Rm, gap, pole); s.set(f"hand {j}", hand(s.c, rb, int(sg), False, tool), Rm, W); s.H = getattr(s, "H", {}); s.H[j] = (Rm, W, sg); return Rm, W, sg
    def flat(s, j, W, fwd, back, pole):
        W, fwd, back, pole = [np.broadcast_to(np.asarray(v, float), (s.n, 3)) for v in (W, fwd, back, pole)]; z = nz(back); x = nz(fwd - z * np.sum(fwd * z, 1, keepdims=True)); Rm = np.stack([x, np.cross(z, x), z], -1); el, W2, gap = two(s.sh[j], W, L1 * s.al, L2 * s.al, pole); s.arm(j, el, W, Rm, gap, pole); s.set(f"hand {j}", hand(s.c, .02, 1 if j == 0 else -1, True), Rm, W)
    def arm(s, j, el, W, Rm, gap, pole): s.gap[f"hand {j}"] = gap; pl_ = nz(np.cross(el - s.sh[j], W - el) + 1e-9); s.set(f"arm {j}", upper(s.c, s.seed + 30 + j), bn(s.sh[j], el, np.cross(W - s.sh[j], pole)), s.sh[j], None if s.al == 1 else np.tile(A(s.al, 1, 1), (s.n, 1))); s.set(f"forearm {j}", fore(s.c, s.seed + 34 + j), bn(el, W, np.cross(W - s.sh[j], pole)), el, None if s.al == 1 else np.tile(A(s.al, 1, 1), (s.n, 1)))
    def legs(s, ank, Rf, knee=(0, -1, .05)):
        """ankles in elf space (list of two), foot turns (list of two)"""
        for j, d in enumerate((-1, 1)):
            h = np.broadcast_to(A(d * HPX, 0, HPZ), (s.n, 3)); a = np.broadcast_to(np.asarray(ank[j], float), (s.n, 3)); po = np.broadcast_to(np.asarray(knee, float) + [d * .18, 0, 0], (s.n, 3)); k, e, gap = two(h, a, LT, LS, po); s.gap[f"foot {j}"] = gap; s.set(f"leg {j}", thigh(s.c, s.seed + 40 + j), bn(h, k, np.cross(po, e - h)), h); s.set(f"shin {j}", shin(s.c, s.seed + 44 + j), bn(k, e, np.cross(po, e - h)), k); s.set(f"foot {j}", foot(s.c, s.seed), np.broadcast_to(Rf[j], (s.n, 3, 3)), e)
    def stand(s, P, yaw, lift=None):
        """feet stay on given spots of the ground: P world spots (globe metres), yaw of each foot in the world"""
        an, Rf = [], []
        for j in (0, 1): w = np.broadcast_to(np.asarray(P[j], float), (s.n, 3)) / s.kc + [0, 0, AH]; w = w if lift is None else w + lift[j][0]; R_ = Rz(np.full(s.n, yaw[j])); R_ = R_ if lift is None else R_ @ Rx(lift[j][1]); an.append(s.local(w)); Rf.append(np.einsum("nji,njk->nik", s.R, R_))
        s.legs(an, Rf)
    def finish(s, gain=1.6, step=1):
        c, sd = s.c, s.seed; dt = s.T[1] - s.T[0]; s.set("body", chest(c, sd), s.Rc, s.pc); s.set("head", head(c, sd), s.Rh, s.ph); hb = s.ph + mv(s.Rh, HB); hw = s.world(hb); RW_ = s.R @ s.Rh
        def sway(tau, g, grav): v = tm(RW_, lag(hw, dt, tau) - hw) * g; q = tm(RW_, A(0, 0, -1.0)); return np.clip(v[:, 1] + grav * q[:, 1], -.8, .8), np.clip(-v[:, 0] - grav * q[:, 0], -.8, .8)
        a1, b1 = sway(.13, gain * 1.5, .35); a2, b2 = sway(.24, gain * 1.3, .55); w1, w2 = [np.sin(s.T * f + sd) * .03 for f in (1.9, 2.7)]; Ra = s.Rh @ Ry(b1 + w1) @ Rx(a1); s.set("hat a", hat_a(c, sd + 50, s.side), Ra, hb); s.set("hat b", hat_b(c, sd + 55, s.side), Ra @ Ry(b2 * .8 + w2) @ Rx(a2 * .8), hb + mv(Ra, TA[2] * [s.side, 1, 1]))
        fr = np.round(s.T * 60); root = hips(c, sd).obj(f"elf {s.num}", s.col); root.rotation_mode = "QUATERNION"; root.scale = (s.k,) * 3; bake(root, "location", fr, s.p * s.kc); bake(root, "rotation_quaternion", fr, quats(s.R)); s.o = {"": root}
        for k, (g, R, p, sca) in s.parts.items():
            o = g.obj(f"elf {s.num} {k}", s.col) if isinstance(g, Acc) else g; o.parent = root; o.rotation_mode = "QUATERNION"; bake(o, "location", fr, np.broadcast_to(p, (s.n, 3)) * SC); bake(o, "rotation_quaternion", fr, quats(R)); s.o[k] = o
            if sca is not None: bake(o, "scale", fr, sca)
        bad = {k: (round(float(v.max()), 3), "at", [round(float(q), 2) for q in s.T[v > .002]][::max(1, int((v > .002).sum()) // 5)]) for k, v in s.gap.items() if v.max() > .002}; print(f"elf {s.num}: {sum(sum(len(q.vertices) - 2 for q in o.data.polygons) for o in s.o.values())} triangles, too far away (m):", bad or "nothing", flush=True); return s
