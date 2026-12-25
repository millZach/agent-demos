"""colour, letters, steam and the light cone: glass post tube over the machine, red letter box, signs, open paint shelf, ribbons, puffs of the two whistles"""
from wl import *
import hall, machine
RED, GRN, BLU, YEL, WHT, ORG, TEA, PNK, PLU = (.62, .015, .012), (.012, .27, .055), (.015, .10, .55), (.90, .55, .03), (.88, .84, .74), (.88, .24, .02), (.02, .42, .42), (.85, .25, .38), (.26, .04, .42)
KP = [(-.600, -.228, -.150), (-.600, -.226, -.060), (-.590, -.215, .050), (-.560, -.195, .160), (-.490, -.150, .265), (-.360, -.050, .345), (-.200, .070, .388), (-.060, .150, .400), (.090, .180, .402), (.220, .140, .400), (.335, .030, .362), (.435, -.080, .300), (.505, -.115, .228), (.518, -.060, .172), (.540, .008, .140), (.580, .055, .112), (.612, .082, .088), (.630, .094, .068)]
def post(W, M, hid):
    r = np.random.default_rng(51); TB = spline(KP, 400); TL = float(np.linalg.norm(np.diff(TB, axis=0), axis=1).sum()); RT = .0185; g = G(500); fr = lambda i: frames((TB[min(i + 1, 399)] - TB[max(i - 1, 0)])[None])[0]
    g.tube(TB, RT, "tubeglass", 24, .5); g.obj("letter tube", W, M); g = G(501)
    for i in range(6, 399, 24): g.lathe([(RT, -.0050), (RT + .0030, -.0044), (RT + .0030, .0044), (RT, .0050)], TB[i], "z", "gold", 28, fr(i))
    for i, s in ((0, -1), (399, 1)): g.lathe([(RT, 0), (RT + .0040, s * .003), (RT + .0085, s * .0145), (RT + .0100, s * .0160)], TB[i], "z", "gold", 28, fr(i))
    # iron brackets that carry the tube: at the crown and at the posts
    for i, q in ((150, (-.155, .100, .220)), (262, (.300, .100, .290))): g.tube(spline([TB[i] - (0, 0, RT), TB[i] * .5 + np.array(q) * .5 + (0, .012, .010), q], 16), .0030, "iron", 8)
    # the red letter box the tube comes from: gold rims, a slot, a small lamp, letters around its foot
    o = np.array([-.600, -.228, ZF]); g.box(o + (0, 0, .006), (.060, .060, .012), "iron", b=.002); g.box(o + (0, 0, .058), (.050, .050, .094), "red", b=.004); g.box(o + (0, 0, .108), (.060, .060, .010), "red", b=.003); g.lathe([(.034, 0), (.026, .008), (.0235, .016), (0, .016)], o + (0, 0, .112), "z", "gold", 28); [g.box(o + (0, 0, z), (.0525, .0525, .003), "gold", b=.0006) for z in (.016, .098)]; g.box(o + (0, -.0255, .078), (.032, .002, .009), "gold", b=.0006); g.box(o + (0, -.0268, .078), (.027, .0012, .0042), "iron", b=.0004); g.box(o + (0, -.0255, .045), (.026, .0014, .018), "paper", None, .0005, 0, WHT); g.box(o + (0, -.0263, .045), (.020, .0008, .012), "paper", None, .0002, 0, (.75, .68, .55)); [g.beam(o + (s * .010, -.0268, .0507), o + (0, -.0268, .0445), .0010, .0006, "iron", .0001) for s in (-1, 1)]; g.ell(o + (0, -.0270, .0445), .0018, "red", seg=8, rings=6)
    for i in range(26): a = r.uniform(-2.9, .3); d = r.uniform(.036, .078); p = o + np.array([d * math.cos(a), d * math.sin(a) * .8, .0008 + .0012 * r.integers(0, 4)]); (np.linalg.norm(p) < .765) and letter(g, p, Rz(r.uniform(0, 6)) @ Rx(r.normal(0, .06)), 1.0)
    g.obj("letter box", W, M, clip=True); g = G(502); letter(g, (0, 0, 0), np.eye(3), 1.28); LT = g.obj("letter", hid, M)
    cu = bpy.data.curves.new("ws tube", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); sp.points.add(399); sp.points.foreach_set("co", np.concatenate([TB, np.ones((400, 1))], 1).astype(np.float32).ravel()); co = bpy.data.objects.new("ws tube", cu); W.objects.link(co); co.hide_render = True
    n = 14; q = GN("letters", np.zeros((n, 3)), dict(s0=(np.arange(n) + r.uniform(-.2, .2, n)) / n * TL, ph=r.uniform(0, 6, n), id=np.arange(n)), W); s = q.m("FLOORED_MODULO", q.m("ADD", q.at("s0"), q.val([(t / 60, .045 * t / 60 + .30 * v) for t, v in zip(FR, run(FR / 60))])), TL); oi = q.n("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = co; sg = q.n("GeometryNodeSampleCurve", mode="LENGTH", use_all_curves=True); q.put(sg.inputs[0], oi.outputs["Geometry"]); q.put(sg.inputs["Length"], s); d = {o.name: o for o in sg.outputs}; sx = q.n("ShaderNodeSeparateXYZ"); q.put(sx.inputs[0], d["Tangent"]); st = q.n("GeometryNodeSetPosition"); q.put(st.inputs[0], q.i.outputs[0]); q.put(st.inputs["Position"], d["Position"]); io = q.n("GeometryNodeInstanceOnPoints"); q.put(io.inputs["Points"], st.outputs[0]); oi = q.n("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = LT; q.put(io.inputs["Instance"], oi.outputs["Geometry"])
    hz = q.m("SQRT", q.m("ADD", q.m("MULTIPLY", sx.outputs[0], sx.outputs[0]), q.m("MULTIPLY", sx.outputs[1], sx.outputs[1]))); side = q.m("SIGN", q.m("ADD", sx.outputs[0], .001)); roll = q.m("ADD", np.pi / 2 - .15, q.m("MULTIPLY", q.m("SINE", q.m("ADD", q.m("MULTIPLY", q.t, 3.4), q.at("ph"))), .32))
    q.put(io.inputs["Rotation"], q.xyz(roll, q.m("MULTIPLY", q.m("ARCTAN2", sx.outputs[2], hz), -1.0), q.m("ARCTAN2", sx.outputs[1], sx.outputs[0]))); q.put(io.inputs["Scale"], q.m("MULTIPLY", q.step(s, 0, .03), q.step(s, TL, TL - .03))); q.put(q.e.inputs[0], io.outputs[0]); return TL
def letter(g, p, R, k):
    """an envelope: paper, flap lines, a red seal, a stamp; lies in x and y, front up"""
    p = np.asarray(p, float); g.box(p, (.0225 * k, .0142 * k, .0011), "paper", R, .0002, 0, (.90, .84, .70)); [g.beam(p + R @ np.array([s * .0108 * k, .0066 * k, .0007]), p + R @ np.array([0, -.0008 * k, .0007]), .0006, .0004, "paint", .0001, 0.0, tuple(R[:, 2])) for s in (-1, 1)]; [g.C.__setitem__(-1 - j, np.broadcast_to(np.array((.42, .30, .18)), g.C[-1 - j].shape)) for j in (0, 1)]; g.ell(p + R @ np.array([0, -.0008 * k, .0009]), (.0024 * k, .0024 * k, .0010), "paint", R, 10, 6, c=RED, a=0.0)
def signs(W, M):
    """a painted board above every station: drop, sun, parcel, bow"""
    g = G(510)
    def disc(P, col, icon):
        P = np.asarray(P, float); R_ = Rz(math.atan2(-P[0], 3.3 + P[1])); f = lambda x, y, z: P + R_ @ np.array([x, y, z]); D = lambda q, y0, y1, m, c=None, n=36: g.lathe([(0, y0), (q, y0), (q, y1), (0, y1)], P, "y", m, n, R_, c=c, a=0.0)
        g.rod(P - (0, 0, .062), P - (0, 0, .018), .0022, "gold", 8); g.lathe([(.0225, -.0030), (.0250, -.0036), (.0262, 0), (.0250, .0036), (.0225, .0030)], P, "y", "gold", 40, R_); D(.0230, -.0022, .0022, "paint", col)
        if icon == "drop": g.ell(f(0, -.0026, -.0030), (.0088, .0010, .0088), "paint", R_, 20, 10, c=WHT, a=0.0); g.add([f(-.0080, -.0032, .0008), f(.0080, -.0032, .0008), f(0, -.0032, .0165)], [(0, 1, 2)], "paint", False, 0.0, None, WHT)
        if icon == "sun": g.ell(f(0, -.0026, 0), (.0075, .0010, .0075), "paint", R_, 20, 10, c=YEL, a=0.0); [g.box(f(.0135 * math.cos(a), -.0028, .0135 * math.sin(a)), (.0065, .0008, .0024), "paint", R_ @ Ry(-a), .0002, 0.0, YEL) for a in np.arange(8) * np.pi / 4]
        if icon == "box": g.box(f(0, -.0028, -.0020), (.0210, .0010, .0160), "paint", R_, .0004, 0.0, WHT); g.box(f(0, -.0034, -.0020), (.0036, .0008, .0162), "paint", R_, .0002, 0.0, RED); g.box(f(0, -.0036, -.0020), (.0212, .0008, .0034), "paint", R_, .0002, 0.0, RED); [g.ell(f(s * .0042, -.0032, .0092), (.0044, .0010, .0028), "paint", R_ @ Ry(-s * .5), 12, 8, c=RED, a=0.0) for s in (-1, 1)]
        if icon == "bow": [(g.ell(f(s * .0080, -.0028, .0030), (.0080, .0012, .0052), "paint", R_ @ Ry(-s * .35), 16, 8, c=RED, a=0.0), g.box(f(s * .0055, -.0030, -.0085), (.0040, .0008, .0130), "paint", R_ @ Ry(s * .45), .0002, 0.0, RED)) for s in (-1, 1)]; g.ell(f(0, -.0036, .0022), (.0034, .0012, .0034), "paint", R_, 12, 8, c=(.40, .01, .01), a=0.0)
    for k, col, ic, dx in (("paint", RED, "drop", .040), ("dry", BLU, "sun", -.034), ("wrap", GRN, "box", .0), ("tie", WHT, "bow", .044)): P, R_ = machine.fr_at(machine.STAT[k]); disc(P + R_ @ np.array([dx, .0 if k != "wrap" else -.030, 0]) + (0, 0, .086 + .064), col, ic)
    for k in ("paint", "tie", "wrap"):              # a painted gold frame on the front of the stations
        P, R_ = machine.fr_at(machine.STAT[k]); F = lambda c, d: g.box(P + R_ @ np.array(c, float), d, "gold", R_, .0002, .5); [F((0, .0500, z), (.082, .0008, .0018)) for z in (.010, .073)]; [F((s * .041, .0500, .0415), (.0018, .0008, .0648)) for s in (-1, 1)]
    P, R_ = machine.fr_at(machine.STAT["paint"]); rr = np.random.default_rng(12)      # colours ran over the edge of the roof
    for i, c in enumerate((RED, GRN, BLU, YEL)):
        for j in range(3):
            x = -.033 + .022 * i + rr.uniform(-.0085, .0085); ln = rr.uniform(.010, .050); L = [(x, .030, .0948), (x, .0515, .0948), (x, .0538, .0925), (x, .0538, .0925 - ln * .5), (x, .0538, .0925 - ln)]; g.tube(spline(np.array([P + R_ @ np.array(v) for v in L]), 24), np.concatenate([np.linspace(.0030, .0018, 20), [.0021, .0026, .0024, .0008]]), "paint", 8, 0.0); g.C[-1] = np.broadcast_to(np.array(c), g.C[-1].shape)
    # ribbons hanging over the front of the wrapping and tying stations
    r = np.random.default_rng(5)
    for k, cols in (("wrap", (RED, YEL, GRN)), ("tie", (GRN, RED, YEL, BLU))):
        P, R_ = machine.fr_at(machine.STAT[k])
        for i, c in enumerate(cols):
            x0 = -.040 + .080 * (i + .5) / len(cols) + r.uniform(-.004, .004); n = 34; u = np.linspace(0, 1, n); ln = r.uniform(.045, .085); tw = r.uniform(0, 6); L = np.stack([x0 + .004 * np.sin(u * 7 + tw), .0565 + .004 * np.sin(u * 9 + tw), .0935 - ln * u], 1); L[:3] = [(x0, .030, .0945), (x0, .046, .0945), (x0, .0555, .0930)]
            v = np.where(u > .75, (u - .75) * 4, 0); L[:, 1] += .010 * v * np.sin(v * 6); L[:, 2] += .012 * v ** 2; w = np.stack([np.cos(u * 3 + tw) * .4 + .8, 0 * u, 0 * u], 1); w /= np.linalg.norm(w, axis=1)[:, None]; X = np.stack([(L + w * s * .0034) @ R_.T + P for s in (-1, 1)]); g.grid(X, "satin", True, 0.0, c=c)
    g.obj("signs and ribbons", W, M)
def paints(W, M):
    """open shelf with paint pots, brushes and spilled colours, near the front on the right"""
    r = np.random.default_rng(77); g = G(520); o = np.array([.512, -.452, ZF]); R_ = Rz(.10); B = lambda c, d, m, a=None, col=None, b=.0012: g.box(o + R_ @ np.array(c, float), d, m, R_, b, a, col); w, h = .112, .150
    [B((s * w / 2, 0, h / 2), (.007, .036, h), "red" if 0 else "oak") for s in (-1, 1)]; B((0, .0165, h / 2), (w, .003, h), "beam"); zz = (.010, .056, .102, .148); [B((0, 0, z), (w, .036, .0050), "pine") for z in zz]; cs_ = [RED, YEL, GRN, BLU, WHT, ORG, TEA, PNK, PLU]; r.shuffle(cs_); n = 0
    for z in zz:
        for i in range(5):
            if r.random() < .10: n += 1; continue
            c = cs_[n % 9]; n += 1; q = r.uniform(.0078, .0096); hh = r.uniform(.017, .028) if z < .14 else r.uniform(.018, .026); p = o + R_ @ np.array([-.043 + .0215 * i + r.normal(0, .001), -.004 + r.normal(0, .002), z + .0025]); op = r.random() < .45
            g.lathe([(0, 0), (q, 0), (q, hh), (q * 1.04, hh + .0008), (q * 1.04, hh + .0020), (q * .92, hh + .0020), (q * .92, hh - .001)], p, "z", "steel", 20); g.lathe([(q * 1.012, hh * .22), (q * 1.012, hh * .80)], p, "z", "paint", 20, a=0.0, c=c); g.lathe([(0, hh - .0006 if op else hh + .0016), (q * .93, hh - .0006 if op else hh + .0016)], p, "z", "paint" if op else "steel", 20, a=0.0, c=c)
            for k in range(3 if op else 1): a = r.uniform(3.4, 6.1); d = np.array([math.cos(a), math.sin(a), 0]); g.tube([p + d * q * 1.03 + (0, 0, hh + .0018), p + d * q * 1.06 + (0, 0, hh - r.uniform(.004, .013))], np.array([.0014, .0018]), "paint", 6, 0.0); g.C[-1] = np.broadcast_to(np.array(c), g.C[-1].shape)
            if op and r.random() < .6: a = r.uniform(0, 6.28); e = p + (0, 0, hh); f = e + np.array([.012 * math.cos(a), .008 * math.sin(a), .020]); g.rod(e, f, .0011, "raw", 7)
    for c, x, y, s in ((RED, -.030, -.034, .010), (BLU, .020, -.040, .008), (YEL, -.004, -.030, .006)): g.ell(o + R_ @ np.array([x, y, .0008]), (s, s * .7, .0009), "paint", nz=.25, seed=int(s * 1e4), c=c, a=0.0)
    p = o + R_ @ np.array([.038, -.034, 0]); g.lathe([(0, 0), (.0110, 0), (.0110, .020), (.0116, .022), (.0100, .022), (.0100, .018)], p, "z", "steel", 20); g.lathe([(0, .0185), (.0100, .0185)], p, "z", "paint", 20, a=0.0, c=GRN); g.tube([p + (-.0104, -.002, .022), p + (-.0112, -.003, .006)], .0020, "paint", 6, 0.0); g.C[-1] = np.broadcast_to(np.array(GRN), g.C[-1].shape); g.rod(p + (0, 0, .018), p + (.014, -.004, .040), .0014, "raw", 7)
    g.obj("paint shelf", W, M)
def steam(W, M, hid):
    """the two whistles of the crown and the engine's valve blow when the machine starts: soft balls that grow, rise and are eaten away"""
    r = np.random.default_rng(66); g = G(530); g.ell((0, 0, 0), (1, 1, 1), "puff", seg=20, rings=12); PF = g.obj("puff", hid, M); B, V, T_, Sz, Li = [], [], [], [], []
    def blow(p, v, t0, t1, dt, s, life):
        for t in np.arange(t0, t1, dt): B.append(np.array(p) + r.normal(0, .0015, 3)); V.append(np.array(v) * r.uniform(.8, 1.25) + r.normal(0, .016, 3)); T_.append(t + r.uniform(0, dt * .7)); Sz.append(s * r.uniform(.7, 1.25)); Li.append(life * r.uniform(.75, 1.25))
    wl_ = [np.array([.045 + s * .135, .062, .390]) for s in (-1, 1)]
    blow(wl_[0], (-.30, -.10, .07), 29.27, 30.05, .022, .046, 1.15); blow(wl_[1], (.30, -.10, .07), 29.40, 30.20, .022, .046, 1.15)
    for s in (-1, 1): p = np.array([.01 + s * .452, -.085, ZF + .022]); blow(p, (s * .20, -.26, .035), 29.24 + .05 * (s > 0), 29.95, .020, .044, 1.2)     # two valves at the feet of the machine blow over the floor
    for k in range(27): t = 30.9 + 1.1 * k; blow(wl_[k % 2], ((-.22, .22)[k % 2], -.07, .07), t, t + .24, .026, .034, .95)
    for k in range(27): t = 29.6 + 1.1 * k; blow((-.030, -.120, -.440), (.03, -.03, .11), t, t + .22, .05, .022, .8)
    n = len(B); q = GN("steam", np.array(B), dict(born=T_, vel=np.array(V), size=Sz, life=Li, sd=r.uniform(0, 9, n), id=np.arange(n)), W); a = q.m("DIVIDE", q.m("SUBTRACT", q.t, q.at("born")), q.at("life")); on = q.m("MULTIPLY", q.m("GREATER_THAN", a, 0.0), q.m("LESS_THAN", a, 1.0)); mp = q.n("GeometryNodeDeleteGeometry", domain="POINT"); q.put(mp.inputs[0], q.i.outputs[0]); q.put(mp.inputs["Selection"], q.m("LESS_THAN", on, .5)); ea = q.m("SUBTRACT", 1.0, q.m("POWER", q.m("SUBTRACT", 1.0, q.m("MAXIMUM", a, 0.0)), 1.8))
    st = q.n("GeometryNodeSetPosition"); q.put(st.inputs[0], mp.outputs[0]); q.put(st.inputs["Offset"], q.v("SCALE", q.at("vel", "FLOAT_VECTOR"), q.m("MULTIPLY", ea, .75))); io = q.n("GeometryNodeInstanceOnPoints"); q.put(io.inputs["Points"], st.outputs[0]); oi = q.n("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = PF; q.put(io.inputs["Instance"], oi.outputs["Geometry"]); q.put(io.inputs["Scale"], q.m("MULTIPLY", q.at("size"), q.m("ADD", .12, q.m("MULTIPLY", ea, .88)))); q.put(io.inputs["Rotation"], q.xyz(q.at("sd"), q.m("MULTIPLY", q.at("sd"), 2.3), 0.0))
    x = io.outputs[0]
    for nm, v in (("age", a), ("seed", q.at("sd"))): sa = q.n("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="INSTANCE"); q.put(sa.inputs[0], x); sa.inputs["Name"].default_value = nm; q.put(sa.inputs["Value"], v); x = sa.outputs[0]
    q.put(q.e.inputs[0], x); q.o.visible_shadow = False; return n
def cone(W, M):
    """light that hangs in the dusty air under the chandelier: two thin shells, no volume"""
    g = G(540); [g.lathe([(a + (b - a) * v, .400 - .672 * v) for v in np.linspace(0, 1, 18)], (0, -.02, 0), "z", "haze", 72, a=0.0) for a, b in ((.345, .430), (.200, .260))]; o = g.obj("light cone", W, M); o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
