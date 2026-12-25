"""world 7, Santa's clockwork toy workshop: bash go.sh world.blend"""
import sys, time as ck; sys.path[:0] = ["/root/work/christmas/w_workshop", "/root/work/christmas/common"]; T0_ = ck.time(); HERE = "/root/work/christmas/w_workshop/"
from wl import *
import mats, toys, hall, machine, elves, den, extra
a_ = args(out="world.blend"); say = lambda *a: print(f"[{ck.time() - T0_:5.1f}]", *a, flush=True)
sc = clean(); W = coll("WORLD"); M = mats.make(); r = np.random.default_rng(21); say("materials")
H = hall.hall(W, M); say("hall"); FIRES = hall.cellar(W, M); say("cellar"); machine.machine(W, M); say("machine"); nb = machine.belt(W, M); machine.chandelier(W, M); machine.lever(W, M); machine.drive(W, M); say("belt", nb); elves.make(W, M); say("elves")
# ---------------------------------------------------------------- toys on the shelves and in heaps
SRC = bpy.data.collections.new("ws toys"); names = toys.shelf(M, SRC); nk = len(toys.K); S_ = np.array(hall.SPOTS); say("kinds", nk, "+ gifts", len(names) - nk, "places on shelves", len(S_))
P, Ro, Sz, Kd = [], [], [], []; last = 0; run_k = 0
for i, (x, y, z, f, s, k) in enumerate(S_):       # shelves in some order: two or three of a kind beside each other, then something else
    if run_k <= 0: last = r.integers(0, len(names)) if r.random() > .16 else nk + r.integers(0, len(names) - nk); run_k = r.integers(1, 4)
    run_k -= 1
    if r.random() < .05: continue
    P.append((x, y, z)); Ro.append(Rz(f + np.pi / 2 - np.pi / 2 + r.normal(0, .22))); Sz.append(s * r.uniform(.82, 1.06)); Kd.append(last)
def heap(x, y, z, q, h, n, sc_=1.35, only=None):
    """parcels lying on each other: from below to above, each higher layer narrower"""
    lay = max(1, int(h / .024))
    for j in range(lay):
        R_ = q * (1 - j / lay * .85); m = max(1, int(n * (1 - j / lay) ** 2 * 2.2 / lay))
        for i in range(m): a = i * 2.399 + j; d = R_ * math.sqrt((i + .5) / m); s = sc_ * r.uniform(.8, 1.25); P.append((x + d * math.cos(a), y + d * math.sin(a), z + j * .0215)); Ro.append(Rz(r.uniform(0, 6.28)) @ Rx(r.normal(0, .05 + .10 * (j > 0))) @ Ry(r.normal(0, .05 + .10 * (j > 0)))); Sz.append(s); Kd.append(nk + r.integers(0, len(names) - nk) if only is None else only[r.integers(0, len(only))])
for h in ((-.555, -.335, ZF, .070, .110, 34), (.560, -.105, ZF, .040, .080, 16), (-.250, .30, ZF, .06, .07, 14), (.330, .32, ZF, .07, .09, 20), (.640, .12, GA[0] + .001, .040, .055, 9), (-.560, .27, GA[1] + .001, .030, .045, 7)): heap(*h)
hall_i = instancer("toys", np.array(P), np.array(Ro), Sz, Kd, SRC, W); say("toys", len(P))
# ---------------------------------------------------------------- sacks, cat, candles, lanterns, garlands, floor things
g = G(200)
def sack(o, q, h, c, seed, full=True):
    t = np.linspace(0, 1, 13); pr = [(q * 1.0 * math.sin(min(1, v * 1.5 + .28) * np.pi / 2) * (1 - .45 * max(0, v - .55) / .45 * (0 if full else 1)), h * v) for v in t]; k = np.random.default_rng(seed); f = lambda a: 1 + .05 * np.cos(a * 5 + seed) + .035 * np.cos(a * 9 + seed * 2); g.lathe([(0, 0)] + pr + [(pr[-1][0] * .93, h * 1.01), (pr[-1][0] * .88, h * .90)], o, "z", "cloth", 40, a=0.0, wob=f, c=c); a = np.linspace(0, 2 * np.pi, 31); g.tube(np.stack([pr[10][0] * f(a) * 1.02 * np.cos(a), pr[10][0] * f(a) * 1.02 * np.sin(a), 0 * a + h * .84], 1) + np.asarray(o, float), .0022, "raw", 6, .5, True); return pr[-1][0]
for x, y, q, h, c, sd in ((-.470, -.505, .052, .100, (.42, .020, .016), 1), (.285, -.610, .031, .034, (.030, .17, .07), 2), (-.500, -.415, .046, .085, (.40, .26, .13), 4), (.606, -.268, .044, .088, (.42, .020, .016), 5), (.625, -.10, .045, .085, (.36, .22, .11), 6)):
    o = np.array([x, y, ZF]); full = h > .06
    if not full:                                   # a sack lying on its side, tied at the neck, with folds, a band and a patch
        R_ = Rz((2.75, -.55)[sd - 2]); Q = R_ @ np.diag([1.0, 1.0, .66]); f = lambda a, sd=sd: 1 + .030 * np.cos(a * 5 + sd) + .022 * np.cos(a * 11 + sd * 2) + .012 * np.cos(a * 17); c_ = o + np.array([0, 0, q * .64])
        g.lathe([(0, -1.08 * q), (.42 * q, -1.05 * q), (.78 * q, -.84 * q), (.97 * q, -.40 * q), (q, .05 * q), (.90 * q, .45 * q), (.62 * q, .82 * q), (.30 * q, 1.06 * q), (.17 * q, 1.16 * q), (.24 * q, 1.26 * q), (.42 * q, 1.44 * q), (.36 * q, 1.45 * q), (.12 * q, 1.30 * q)], c_, "x", "cloth", 72, Q, a=0.0, wob=f, c=c); g.lathe([(.18 * q, 1.12 * q), (.235 * q, 1.14 * q), (.235 * q, 1.18 * q), (.18 * q, 1.20 * q)], c_, "x", "gold", 24, Q)
        g.lathe([(1.004 * q, -.10 * q), (1.022 * q, -.07 * q), (1.022 * q, .10 * q), (.995 * q, .14 * q)], c_, "x", "cloth", 72, Q, a=0.0, wob=f, c=(.72, .64, .46))
    else: w_ = sack(o, q, h, c, sd, True)
    if full:
        for i in range(16): k = list(toys.K)[r.integers(0, len(toys.K))]; t_ = G(300 + i); toys.K[k](t_); a = i * 2.4; d = w_ * .72 * math.sqrt(i / 16); g.join(t_, Rz(r.uniform(0, 6)) @ Rx(r.normal(0, .5)) @ Ry(r.normal(0, .4)), o + (d * math.cos(a), d * math.sin(a), h * .90), 1.15)
# cat, curled up beside the sleeper
o = np.array([-.334, -.606, ZF]); g.ell(o + (0, 0, .010), (.0190, .0140, .0100), "fur", c=(.62, .28, .08), a=0.0, nz=.08); g.ell(o + (-.0150, -.0080, .0110), (.0074, .0070, .0064), "fur", c=(.66, .31, .09), a=0.0); [g.lathe([(.0028, 0), (.0002, .0058)], o + (-.0150 + s * .0042, -.0075, .0155), "z", "fur", 7, c=(.55, .22, .06), a=0.0) for s in (-1, 1)]; t = np.linspace(-.4, 2.6, 18); g.tube(np.stack([.0215 * np.cos(t - 1.2), .0165 * np.sin(t - 1.2) - .001, 0 * t + .0045], 1) + o, np.linspace(.0036, .0026, 18), "fur", 8, 0.0); g.C[-1] = np.broadcast_to(np.array((.60, .27, .08)), g.C[-1].shape)
FL = []                                            # flames
def candle(p, h=.016, q=.0034, dish=True):
    p = np.asarray(p, float); g.lathe([(0, 0), (q, 0), (q * 1.02, h * .5), (q * .92, h * .96), (q * .6, h), (0, h * .97)], p, "z", "paper", 10, c=(.86, .78, .60), a=0.0); dish and g.lathe([(0, 0), (.0085, 0), (.0095, .0024), (.0080, .0016), (0, .0014)], p, "z", "brass", 16); g.rod(p + (0, 0, h * .95), p + (0, 0, h + .0025), .0004, "iron", 5); FL.append(p + np.array([0, 0, h + .0020]))
for p in H["flames"]: FL.append(p)
for p, h_, q_ in den.ground(W, M): candle(p, h_, q_, False)
for p in ((-.40, -.085, ZF + .031), (.17, -.092, ZF + .031), (-.02, -.090, ZF + .031), (-.332, .085, .222), (-.238, .085, .222), (.328, -.587, ZF + .051), (-.535, -.560 + .10, ZF), (.06, -.44, hall.CELL + .001), (-.16, -.42, hall.CELL + .001), (-.292, -.632, ZF), (.030, -.712, ZF)): candle(p)
for k, z in enumerate(GA):
    for a in np.radians((26, 58, 88, 121, 150, 178)):
        if k and (abs(a - hall.WIN) < .26 or abs(a - 2.857) < .2): continue
        candle(hall.cs(a) * (hall.R0G[k] + .002) + np.array([0, 0, z + .093]), .013, .0030)
def lantern(p, s=1.0):
    p = np.asarray(p, float); g.lathe([(0, 0), (.0100, 0), (.0100, .003), (.0080, .004)], p, "z", "iron", 12, a=.5); g.lathe([(.0072, .004), (.0078, .012), (.0066, .022)], p, "z", "glass", 14); g.lathe([(.0085, .022), (.0095, .023), (.0060, .029), (.0024, .032), (0, .033)], p, "z", "iron", 12); [g.rod(p + (.0084 * math.cos(a), .0084 * math.sin(a), .003), p + (.0084 * math.cos(a), .0084 * math.sin(a), .024), .0007, "iron", 5) for a in np.arange(4) * np.pi / 2 + .4]; g.lathe([(0, .005), (.0030, .006), (.0042, .012), (.0020, .019), (0, .021)], p, "z", "lamplight", 10, a=.5); v = np.linspace(0, np.pi, 12); g.tube(np.stack([.0055 * np.cos(v), 0 * v, .031 + .0095 * np.sin(v)], 1) + p, .0006, "iron", 5)
for a in np.radians((14, 62, 118, 166)):          # under the first gallery, and in the cellar from the beams
    p = hall.cs(a) * .553 + np.array([0, 0, -.078]); lantern(p); g.rod(p + (0, 0, .040), p + (0, 0, .052), .0007, "iron", 5)
for p in ((.440, -.330, -.420), (-.250, -.285, -.415), (.46, -.02, -.41), (.02, -.24, -.415)): lantern(p); g.rod(np.array(p) + (0, 0, .040), np.array(p) + (0, 0, .075), .0007, "iron", 5)
for x in (-1, 1):                                  # on the side walls, between the ribs
    for z in (-.120, .100): p = np.array([x * (hall.rw(z) - .040), .012, z]); lantern(p, 1.0); g.tube(np.array([p + (0, 0, .040), p + (x * .018, 0, .046), p + (x * .040, 0, .030)]), .0012, "iron", 6)
b_ = G(260); [b_.ell(p, q, "bounce2" if q > .02 else "bounce", seg=14, rings=9) for p, q in (((-.660, .02, -.135), .013), ((.660, .02, -.135), .013), ((-.655, .02, .085), .013), ((.655, .02, .085), .013), ((-.170, -.225, -.395), .028), ((.395, -.225, -.400), .026))]; o = b_.obj("lantern light", W, M); o.visible_camera = o.visible_glossy = o.visible_shadow = o.visible_transmission = False
nl = 0; NP = []                                   # garlands of fir twigs along both galleries, red bows, small golden balls
for k, z in enumerate(GA):
    n = 15
    for i in range(n):
        a0, a1 = [hall.A0 + (hall.A1 - hall.A0) * (i + q) / n for q in (0, 1)]
        if k == 1 and (abs((a0 + a1) / 2 - hall.WIN) < .32 or abs((a0 + a1) / 2 - 2.857) < .22): continue
        RG_ = hall.R0G[k] - .0065; u = np.linspace(0, 1, 46); a = a0 + (a1 - a0) * u; zz = z + .080 - .034 * 4 * u * (1 - u); C = np.stack([RG_ * np.cos(a), RG_ * np.sin(a), zz], 1); g.tube(C, .0040, "needles", 6)
        for q in range(150): j = r.integers(0, 46); d = r.normal(0, 1, 3); d /= np.linalg.norm(d); NP.append((C[j], C[j] + d * r.uniform(.007, .0125)))
        for j in range(4, 44, 6): g.ell(C[j] + r.normal(0, .002, 3) - (0, 0, .005), .0032, "gold" if (j // 6) % 2 else "paint", c=(.60, .02, .015), a=0.0, seg=10, rings=7)
        p = C[0]; [g.ell(p + np.array([-math.sin(a0), math.cos(a0), 0]) * s * .0085 + (0, 0, .001) - hall.cs(a0) * .004, (.0080, .0036, .0055), "cloth", R=Rz(a0 + np.pi / 2) @ Ry(s * .35), c=(.58, .02, .015), a=0.0, seg=12, rings=8) for s in (-1, 1)]; g.ell(p - hall.cs(a0) * .006, .0032, "cloth", c=(.50, .015, .012), a=0.0, seg=8, rings=6); [g.beam(p - hall.cs(a0) * .005, p - hall.cs(a0) * .005 + np.array([-math.sin(a0), math.cos(a0), 0]) * s * .008 - (0, 0, .024), .0050, .0008, "cloth", .0002) for s in (-1, 1)]; g.C[-1] = np.broadcast_to(np.array((.55, .02, .015)), g.C[-1].shape); g.C[-2] = np.broadcast_to(np.array((.55, .02, .015)), g.C[-2].shape)
NP = np.array(NP); g.beam(NP[:, 0], NP[:, 1], .0017, .0009, "needles", .0002); say("needles", len(NP))
# desk with the end of the letter tube, mail bag, crates, broom, bucket, tools on the plinth, mugs
for a, c in ((np.radians(170), 1), (np.radians(9), -1)): R_ = hall.radial(a); p = hall.cs(a) * .665 + np.array([0, 0, .0]); g.box(p + (0, 0, .040), (.062, .040, .005), "oak", R_); [g.box(p + R_ @ np.array([sx * .026, sy * .015, .019]), (.006, .006, .038), "beam", R_) for sx in (-1, 1) for sy in (-1, 1)]; [g.box(p + (r.normal(0, .010), r.normal(0, .008), .0435 + .0012 * i), (.018, .013, .0011), "paper", Rz(r.uniform(0, 6)), .0002, 0, (.86, .80, .66)) for i in range(14)]
g.rod((.50, -.545, ZF), (.533, -.50, ZF + .120), .0017, "raw", 8); g.ell((.4985, -.547, ZF + .010), (.011, .006, .012), "raw", nz=.1); g.lathe([(0, 0), (.0110, 0), (.0135, .024), (.0128, .024), (.0110, .004)], (.216, -.652, ZF), "z", "steel", 20); g.ell((.216, -.652, ZF + .019), (.0120, .0120, .006), "sawdust", a=1.0, half=True)
for p, c in (((-.10, -.094, ZF + .031), (.55, .03, .02)), ((.355, -.595, ZF + .051), (.05, .20, .30))): g.lathe([(0, 0), (.0046, 0), (.0050, .0100), (.0044, .0100), (.0042, .0012), (0, .0012)], p, "z", "paint", 14, c=c, a=0.0); v = np.linspace(-1.3, 1.3, 9); g.tube(np.stack([.0048 + .0036 * np.cos(v), 0 * v, .005 + .0036 * np.sin(v)], 1) + np.array(p), .0008, "paint", 6, 0.0); g.C[-1] = np.broadcast_to(np.array(c), g.C[-1].shape)
g.boxes([(-.62 + .040 * (i % 2), -.06 + .02 * (i // 2), ZF + .020 + .040 * (i // 2)) for i in range(4)], (.040, .044, .036), None, .0015, "pine")
g.obj("things", W, M, clip=True); say("things")
# flames: a drop of light each, three tongues of different size, they lean and stretch a little
hid = bpy.data.collections.new("ws bits"); g = G(210); g.lathe([(0, 0), (.0016, .0010), (.0022, .0028), (.0015, .0060), (.0005, .0092), (0, .0105)], (0, 0, 0), "z", "flame", 10, a=.5); FO = g.obj("flame", hid, M); FL = np.array(FL)
q = GN("flames", FL, dict(ph=r.uniform(0, 60, len(FL)), id=np.arange(len(FL))), W); n1 = q.n("ShaderNodeTexNoise", noise_dimensions="1D"); q.put(n1.inputs["W"], q.m("ADD", q.m("MULTIPLY", q.t, 1.7), q.at("ph"))); n1.inputs["Scale"].default_value = 1.0; n1.inputs["Detail"].default_value = 2; w1 = n1.outputs[0]; io = q.n("GeometryNodeInstanceOnPoints"); q.put(io.inputs["Points"], q.i.outputs[0]); oi = q.n("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = FO; q.put(io.inputs["Instance"], oi.outputs["Geometry"]); q.put(io.inputs["Scale"], q.xyz(1.0, 1.0, q.m("ADD", .75, q.m("MULTIPLY", w1, .6)))); q.put(io.inputs["Rotation"], q.xyz(q.m("MULTIPLY", q.m("SUBTRACT", w1, .5), .7), q.m("MULTIPLY", q.m("SUBTRACT", w1, .5), .5), 0.0)); q.put(q.e.inputs[0], io.outputs[0])
# ---------------------------------------------------------------- sawdust on the open floor, with the clue
x = np.linspace(-.74, .74, 760); y = np.linspace(-.735, -.08, 340); X, Y = np.meshgrid(x, y); c0, c1 = np.array([-.190, -.578]), np.array([-.026, -.676]); u = (c1 - c0) / np.linalg.norm(c1 - c0); L = np.linalg.norm(c1 - c0); al = (X - c0[0]) * u[0] + (Y - c0[1]) * u[1]; la = -(X - c0[0]) * u[1] + (Y - c0[1]) * u[0] + .004 * np.sin(al * 16); gr = np.abs(np.abs(la) - .034); inr = S(0, .012, al) * (1 - S(L - .012, L, al)); line = (1 - S(.0050, .0074, gr)) * inr; bank = np.exp(-((gr - .0092) / .0030) ** 2) * inr
am = .10 + .74 * np.exp(-(((al - L / 2) / (L * .80)) ** 2 + (la / .078) ** 2) ** 2) + .55 * np.exp(-(((X - .375) / .10) ** 2 + ((Y + .60) / .07) ** 2)) + .20 * vn(np.stack([X, Y, 0 * X], -1), 9, 4, 3) - .35 * S(-.35, -.10, Y); am = np.where(line > 0, am * (1 - line) - line * .9, am) + bank * .35; Z = ZF + .0006 + .0030 * np.clip(am - .35, 0, 1) + bank * .0018
g = G(220); ok = X ** 2 + Y ** 2 + ZF ** 2 < .7825 ** 2; X3 = np.stack([X, Y, Z], -1); h_, w_ = X.shape; i, j = np.meshgrid(np.arange(h_ - 1), np.arange(w_ - 1), indexing="ij"); k = (i * w_ + j); f = np.stack([k, k + 1, k + w_ + 1, k + w_], -1).reshape(-1, 4); keep = ok.ravel()[f].all(1); g.add(X3.reshape(-1, 3), f[keep], "sawdust", True, am.ravel()); so = g.obj("sawdust", W, M); so.visible_shadow = False
# ---------------------------------------------------------------- post tube with flying letters, signs, paint shelf, steam, light cone
say("letters", extra.post(W, M, hid)); extra.signs(W, M); extra.paints(W, M); say("steam", extra.steam(W, M, hid)); extra.cone(W, M)
u_ = np.array(u); nn = np.array([-u_[1], u_[0]]); g = G(221)      # dark boards under the two lines
for sg in (-1, 1): al_ = np.linspace(.002, L - .002, 90); pe = sg * .034 - .004 * np.sin(al_ * 16); g.grid(np.array([np.concatenate([c0 + u_ * al_[:, None] + nn * (pe + q)[:, None], np.full((90, 1), ZF + .0004)], 1) for q in (-.0085, .0085)]), "beam", False, 0.0, flip=False)
g.obj("lines", W, M)
# ---------------------------------------------------------------- a small gear train that already ticks before the light comes
T = np.arange(26.5, 60.5, .05); n = T / .5; tick = np.floor(n) + S(.0, .16, n % 1); p0 = np.array([.240, .046, .327]); tr = ((.026, 26, 0, 0), (.013, 13, 38, .0), (.019, 19, -20, .0)); c = p0.copy(); f0 = tick * 2 * np.pi / 26 * 1.0; prev = None
for i, (q_, z, dg, _) in enumerate(tr):
    if prev is not None: a = math.radians(dg); c = c + (prev[0] + q_) * np.array([math.cos(a), 0, math.sin(a)]); f0 = machine.meshed(a, prev[1], z, f0)
    o = gear(q_, z, .006, 5 if i != 1 else 4, ("gold", "copper", "brass")[i], .24, .15, armw=.16).obj(f"small wheel {i}", W, M, c.copy()); bake(o, "rotation_euler", T * 60, -f0, idx=1); prev = (q_, z)
g = G(240); g.box(p0 + (.030, .016, -.004), (.110, .006, .066), "oak", b=.0015); g.box(p0 + (.030, .016, -.004), (.116, .004, .072), "gold", b=.001); g.obj("small train board", W, M)
# ---------------------------------------------------------------- dust in the light, flakes behind the window
g = G(250); g.ell((0, 0, 0), (1, 1, 1), "mote", seg=6, rings=4); MO = g.obj("mote", hid, M); n = 1100; D = r.uniform(-1, 1, (n, 3)) * (.62, .50, .30) + (0, -.12, .06); D = D[np.linalg.norm(D, axis=1) < .74]; m_ = 900; ra, rt = .43 * np.sqrt(r.random(m_)), r.uniform(0, 6.283, m_); D = np.concatenate([D, np.stack([ra * np.cos(rt), ra * np.sin(rt) - .06, r.uniform(-.24, .37, m_)], 1)]); n = len(D); q = GN("dust", D, dict(size=.00032 + .00045 * r.random(n) ** 2.5, ph=r.uniform(0, 6.28, n), sp=r.uniform(.3, 1.0, n), id=np.arange(n)), W); ph = q.at("ph"); w_ = q.m("MULTIPLY", q.t, q.at("sp")); st = q.n("GeometryNodeSetPosition"); q.put(st.inputs[0], q.i.outputs[0]); q.put(st.inputs["Offset"], q.xyz(q.m("MULTIPLY", q.m("SINE", q.m("ADD", w_, ph)), .020), q.m("MULTIPLY", q.m("COSINE", q.m("ADD", q.m("MULTIPLY", w_, .8), ph)), .016), q.m("MULTIPLY", q.m("SINE", q.m("ADD", q.m("MULTIPLY", w_, .55), q.m("MULTIPLY", ph, 2.0))), .024))); io = q.n("GeometryNodeInstanceOnPoints"); q.put(io.inputs["Points"], st.outputs[0]); oi = q.n("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = MO; q.put(io.inputs["Instance"], oi.outputs["Geometry"]); q.put(io.inputs["Scale"], q.at("size")); q.put(q.e.inputs[0], io.outputs[0]); q.o.visible_shadow = False
g = G(251); g.ell((0, 0, 0), (1, 1, 1), "flake", seg=6, rings=4); FO = g.obj("flake", hid, M); n = 420; a = hall.WIN + r.uniform(-.34, .34, n); q_ = r.uniform(.745, .775, n) * np.cos(r.uniform(0, .45, n)); D = np.stack([q_ * np.cos(a), q_ * np.sin(a), r.uniform(-.03, .37, n)], 1); q = GN("window snow", D, dict(size=r.uniform(.0010, .0024, n), fall=r.uniform(.04, .075, n), ph=r.uniform(0, 6.28, n), id=np.arange(n)), W); sx = q.n("ShaderNodeSeparateXYZ"); q.put(sx.inputs[0], q.n("GeometryNodeInputPosition").outputs[0]); zz = q.m("WRAP", q.m("SUBTRACT", sx.outputs[2], q.m("MULTIPLY", q.at("fall"), q.t)), .37, -.03); st = q.n("GeometryNodeSetPosition"); q.put(st.inputs[0], q.i.outputs[0]); q.put(st.inputs["Position"], q.xyz(q.m("ADD", sx.outputs[0], q.m("MULTIPLY", q.m("SINE", q.m("ADD", q.t, q.at("ph"))), .008)), sx.outputs[1], zz)); io = q.n("GeometryNodeInstanceOnPoints"); q.put(io.inputs["Points"], st.outputs[0]); oi = q.n("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = FO; q.put(io.inputs["Instance"], oi.outputs["Geometry"]); q.put(io.inputs["Scale"], q.m("MULTIPLY", q.at("size"), q.m("MULTIPLY", q.step(zz, -.03, .0), q.step(zz, .37, .34)))); q.put(q.e.inputs[0], io.outputs[0])
# firs in the snow outside, seen through the window and beside the house
g = G(252)
for x_, y_, z_, s in ((.545, .515, -.03, .80), (.605, .445, -.03, .62), (.640, .395, -.04, .85), (.755, .015, -.075, .42), (.757, .075, -.075, .32), (-.755, .010, -.075, .46), (-.757, .080, -.075, .34)):
    for i in range(7): v = i / 7; q_ = .055 * s * (1 - v) ** .9 + .003; z0 = z_ + .20 * s * v + .02 * s; f = lambda t, i=i: 1 + .16 * np.cos(t * 7 + i * 1.7) + .08 * np.cos(t * 15 + i); g.lathe([(0, z0 + .045 * s), (q_ * .45, z0 + .024 * s), (q_, z0), (q_ * .85, z0 - .002), (0, z0 + .012 * s)], (x_, y_, 0), "z", "needles", 28, wob=f); (y_ > .3) and g.lathe([(0, z0 + .0475 * s), (q_ * .42, z0 + .0275 * s), (q_ * .80, z0 + .010 * s), (q_ * .70, z0 + .009 * s)], (x_, y_, 0), "z", "snow", 28, wob=f)
g.obj("firs outside", W, M, clip=True); say("dust, letters, snow")
# ---------------------------------------------------------------- light
KEY = [(29.18, 0.0), (29.24, .16), (29.33, .52), (29.44, .92), (29.56, 1.06), (29.80, 1.0)]
for sk, st in mats.KEYED: key(sk, "default_value", [(t, st * v) for t, v in KEY])
def area(name, p, to, w, col, size, sh="DISK"): o = lamp(name, W, p, w, col, .05, "AREA"); o.data.shape = sh; o.data.size = size; o.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o
K1 = area("KEYLIGHT ring", (0, -.10, .424), (0, -.10, -1), 0, mats.GOLD, .78); K1.data.spread = 2.3; K2 = lamp("KEYLIGHT up", W, (0, .14, .545), 0, mats.GOLD, .06); K3 = area("KEYLIGHT front", (-.360, -.520, .270), (-.080, .0, -.030), 0, (1.0, .66, .24), .15); K3.data.spread = 1.75
for k, w in ((K1, 5.6), (K2, .70), (K3, 2.5)): key(k.data, "energy", [(t, w * v) for t, v in KEY])
T = np.arange(26.5, 60.1, 1 / 10.); fk = 1 + .16 * vn(np.stack([T * 2.3, 0 * T, 0 * T], 1), 1, 3, 3)
for nm, p, w, col, s in (("forge glow", (-.300, .315, ZF + .130), 1.25, (1.0, .30, .06), .03), ("boiler glow", (.150, -.330, hall.CELL + .095), 1.05, (1.0, .32, .07), .03)): o = lamp(nm, W, p, w, col, s); bake(o.data, "energy", T * 60, w * fk)
lamp("boiler glow 2", W, (-.415, -.320, -.500), .75, (1.0, .32, .07), .03); fl_ = lamp("KEYLIGHT warm front", W, (.03, -.745, -.030), .12, (1.0, .56, .22), .05); fl_.visible_glossy = False; key(fl_.data, "energy", [(t, .26 + .71 * v) for t, v in KEY]); wn = lamp("window night", W, (.32, -.30, .30), 26.0, (.07, .24, 1.0), .0016, "SPOT"); wn.data.spot_size = .36; wn.data.spot_blend = .6; wn.rotation_euler = (Vector((-.115, -.625, ZF)) - Vector((.32, -.30, .30))).to_track_quat("-Z", "Y").to_euler()
# bars of the window in front of the cold light: a window of moonlight lies over the sawdust
R_ = np.array(wn.rotation_euler.to_matrix()); g = G(261); c_ = np.array(wn.location) + R_ @ np.array([0, 0, -.050]); [g.box(c_ + R_ @ np.array([x, 0, 0]), (.00055, .022, .0003), "iron", R_, .0001) for x in np.linspace(-.0068, .0068, 5)]; [g.box(c_ + R_ @ np.array([0, y, 0]), (.0140, .00045, .0003), "iron", R_, .0001) for y in np.linspace(-.0110, .0065, 7)]
for s_ in (-1, 1): g.box(c_ + R_ @ np.array([s_ * .0118, 0, 0]), (.0100, .040, .0004), "iron", R_, .0001)
g.box(c_ + R_ @ np.array([0, -.0160, 0]), (.040, .0100, .0004), "iron", R_, .0001); t = np.linspace(0, np.pi, 15); g.grid(np.array([np.stack([.0068 * np.cos(t), .0065 + .0055 * np.sin(t), 0 * t], 1) @ R_.T + c_, np.stack([.012 * np.cos(t), .0065 + .014 * np.sin(t), 0 * t], 1) @ R_.T + c_]), "iron"); o = g.obj("window shadow", W, M); o.visible_camera = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False
for o in W.all_objects:
    if o.type == "LIGHT": o.visible_camera = False
# the moon outside reaches in only a little: a clear ball that takes part of the light out of the shadows
n = N("w shade"); lp = n("LightPath").outputs["Is Shadow Ray"]; sh = ball("shade", .7842, W, n.out(n("BsdfTransparent", None, Color=n("Mix", dict(data_type="RGBA"), Factor=lp, i6=(1, 1, 1), i7=(.42, .42, .42)).outputs[2])), 96, 64); sh.visible_diffuse = sh.visible_glossy = False
# the finer workers and toys of the moon's builder (own copy of their file), mine go out
if os.path.exists(HERE + "parts_copy.blend"):
    for o in [o for o in W.all_objects if o.name.split(" ")[0] == "elf" and o.name.split(" ")[1].split(".")[0] in ("1", "2", "3", "5")]: bpy.data.objects.remove(o, do_unlink=True)
    with bpy.data.libraries.load(HERE + "parts_copy.blend") as (src, dst): dst.collections = [c for c in src.collections if c == "ELVES"]
    if dst.collections:
        E_ = dst.collections[0]; W.children.link(E_); mv_ = bpy.data.objects.new("elf 11 place", None); mv_.location = (-.012, .024, 0); W.objects.link(mv_)
        for o in E_.all_objects:
            if o.name.startswith("elf 11") or any(c.name.startswith("elf 11") for c in o.users_collection):
                if o.parent is None: o.parent = mv_
        say("workers", len(E_.all_objects))
    with bpy.data.libraries.load(HERE + "parts_copy.blend") as (src, dst): dst.collections = [c for c in src.collections if c == "TOYS"]
    if dst.collections:                            # finer rocking horse, engine, teddy, nutcracker for the belt, raw and painted
        bt = bpy.data.collections["ws belt toys"]; old = {o.name: o for o in bt.objects}
        for o in list(dst.collections[0].objects):
            k = o.name.split(".")[0]; bt.objects.unlink(old[k]); old[k].name = "x " + k; o.name = k; bt.objects.link(o)
        for o in [o for o in bpy.data.objects if o.name.startswith("x ")]: bpy.data.objects.remove(o)
        bpy.data.collections.remove(dst.collections[0]); say("belt toys", [o.name for o in bt.objects][:4], len(bt.objects))
machine.curtains(W, M)
sc.frame_set(1812); tri = 0
for o in list(W.all_objects) + [x for c in bpy.data.collections if c.name.startswith("ws ") for x in c.objects]:
    if o.type == "MESH": lt = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("loop_total", lt); tri += int((lt - 2).sum())
say("triangles", tri, "objects", len(W.all_objects), "lamps", sum(o.type == "LIGHT" for o in W.all_objects), "belt", machine.PL)
[bpy.data.images.remove(q) for q in list(bpy.data.images) if q.users == 0]; bpy.ops.file.pack_all(); bad = [q.name for q in bpy.data.images if q.source == "FILE" and not q.packed_file]; assert not bad, ("not packed", bad)
bpy.ops.wm.save_as_mainfile(filepath=HERE + "tmp_" + a_["out"], compress=False, relative_remap=False); os.replace(HERE + "tmp_" + a_["out"], HERE + a_["out"]); say("saved", os.path.getsize(HERE + a_["out"]) // 1000000, "MB")
