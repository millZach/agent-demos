# ---- everything that moves, and the lamps. Runs inside build.py ----
KT = np.r_[0, np.arange(21, 33, .1), np.arange(33, 60.6, .25)]
def wig(o, path, idx, fn, T=KT):
    """keys fn(t) on one channel for the whole film"""
    for t in T:
        v = float(fn(t)); q = getattr(o, path); q[idx] = v; o.keyframe_insert(path, index=idx, frame=t * 60)
def empty(nm, loc=(0, 0, 0), par=None): e = bpy.data.objects.new("L " + nm, None); W.objects.link(e); e.location = np.asarray(loc, float) * S; e.parent = par; return e
def nodes(name, o):
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); m = o.modifiers.new(name, "NODES"); m.node_group = g; q = g.nodes.new; L = g.links.new
    def mt_(op, a, b=0.0, c=0.0):
        n_ = q("ShaderNodeMath"); n_.operation = op
        for i_, v_ in enumerate((a, b, c)):
            if isinstance(v_, bpy.types.NodeSocket): L(v_, n_.inputs[i_])
            else: n_.inputs[i_].default_value = v_
        return n_.outputs[0]
    def at(nm, ty="FLOAT"): a = q("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs["Name"].default_value = nm; return a.outputs["Attribute"]
    return g, q, L, mt_, at, q("NodeGroupInput").outputs[0], q("NodeGroupOutput").inputs[0], q("GeometryNodeInputSceneTime").outputs["Seconds"]
def vec(q, L, op, a, b=None, sc=None):
    n_ = q("ShaderNodeVectorMath"); n_.operation = op
    for i_, v_ in ((0, a), (1, b)):
        if v_ is None: continue
        if isinstance(v_, bpy.types.NodeSocket): L(v_, n_.inputs[i_])
        else: n_.inputs[i_].default_value = v_
    if sc is not None: L(sc, n_.inputs["Scale"]) if isinstance(sc, bpy.types.NodeSocket) else n_.inputs["Scale"].__setattr__("default_value", sc)
    return n_.outputs[0]
def xyz_(q, L, v): n_ = q("ShaderNodeSeparateXYZ"); L(v, n_.inputs[0]); return n_.outputs[0], n_.outputs[1], n_.outputs[2]
def comb(q, L, *a):
    n_ = q("ShaderNodeCombineXYZ")
    for i_, v_ in enumerate(a): L(v_, n_.inputs[i_]) if isinstance(v_, bpy.types.NodeSocket) else n_.inputs[i_].__setattr__("default_value", v_)
    return n_.outputs[0]
def fattr(me, nm, v, ty="FLOAT"): me.attributes.new(nm, ty, "POINT").data.foreach_set("vector" if ty == "FLOAT_VECTOR" else "value", np.asarray(v, np.float32).ravel())
# waves: run towards the beach, stand up near the edge
W_K, W_W = 2 * pi / 3.6, 2 * pi / 3.2
def wave(x, y, t): d = -float(shore(x, y)); A = (.042 + .040 * np.exp(-((d - 1) / 1.2) ** 2)) * float(sm(-3.0, .4, d) if d < .4 else 1); ph = W_K * d + W_W * t + 1.2 * np.sin(.45 * x); return A * (np.sin(ph) + .22 * np.sin(2 * ph + .6)) + .016 * np.sin(1.9 * x + 1.3 * y + 2.1 * t) + .012 * np.sin(-1.1 * x + 2.3 * y + 2.7 * t)
g, q, L, m_, at, gi, go, sec = nodes("waves", wo); px, py, pz = xyz_(q, L, q("GeometryNodeInputPosition").outputs[0]); x, y = m_("DIVIDE", px, S), m_("DIVIDE", py, S); d = at("d"); e1 = m_("DIVIDE", m_("SUBTRACT", d, 1.0), 1.2); A = m_("ADD", .042, m_("MULTIPLY", .040, m_("EXPONENT", m_("MULTIPLY", m_("MULTIPLY", e1, e1), -1.0)))); ph = m_("ADD", m_("ADD", m_("MULTIPLY", d, W_K), m_("MULTIPLY", sec, W_W)), m_("MULTIPLY", 1.2, m_("SINE", m_("MULTIPLY", x, .45)))); h = m_("MULTIPLY", A, m_("ADD", m_("SINE", ph), m_("MULTIPLY", .22, m_("SINE", m_("ADD", m_("MULTIPLY", ph, 2.0), .6)))))
h = m_("ADD", h, m_("ADD", m_("MULTIPLY", .016, m_("SINE", m_("ADD", m_("ADD", m_("MULTIPLY", x, 1.9), m_("MULTIPLY", y, 1.3)), m_("MULTIPLY", sec, 2.1)))), m_("MULTIPLY", .012, m_("SINE", m_("ADD", m_("ADD", m_("MULTIPLY", x, -1.1), m_("MULTIPLY", y, 2.3)), m_("MULTIPLY", sec, 2.7))))))
sa = q("GeometryNodeStoreNamedAttribute"); sa.data_type = "FLOAT"; sa.domain = "POINT"; L(gi, sa.inputs["Geometry"]); sa.inputs["Name"].default_value = "h"; L(h, sa.inputs["Value"]); sp = q("GeometryNodeSetPosition"); L(sa.outputs[0], sp.inputs["Geometry"]); L(comb(q, L, 0.0, 0.0, m_("MULTIPLY", h, S)), sp.inputs["Offset"]); L(sp.outputs[0], go)
# wind in the leaves, swell in the weed
def sway(o, amp, sp_, kx=.55):
    g, q, L, m_, at, gi, go, sec = nodes("sway " + o.name, o); ca = at("col", "FLOAT_COLOR"); sc_ = q("FunctionNodeSeparateColor"); L(ca, sc_.inputs[0]); al = sc_.outputs[3]; px, py, pz = xyz_(q, L, q("GeometryNodeInputPosition").outputs[0]); ph = m_("ADD", m_("ADD", m_("MULTIPLY", px, kx / S), m_("MULTIPLY", py, .30 / S)), m_("MULTIPLY", pz, .42 / S))
    wv = lambda a, b, c: m_("ADD", m_("SINE", m_("SUBTRACT", ph, m_("MULTIPLY", sec, a * sp_))), m_("MULTIPLY", c, m_("SINE", m_("ADD", m_("MULTIPLY", ph, 2.3), m_("MULTIPLY", sec, b * sp_))))); of = comb(q, L, *[m_("MULTIPLY", m_("MULTIPLY", al, k_ * S), w_) for k_, w_ in zip(amp, (wv(1.55, 3.1, .45), wv(1.2, 2.6, .4), wv(1.9, 3.7, .5)))]); sp = q("GeometryNodeSetPosition"); L(gi, sp.inputs["Geometry"]); L(of, sp.inputs["Offset"]); L(sp.outputs[0], go)
for nm in ("frond", "bulb"): sway(st[nm], (.17, .08, .13), 1.0)
sway(st["leaf"], (.10, .06, .05), 1.25); sway(st["petal"], (.10, .06, .05), 1.25); sway(st["weed"], (.26, .10, .03), .75); sway(st["tent"], (.13, .08, .03), .8); say("sway")
# canoe: bow on the sand, stern afloat
cr = empty("canoe", (3.95, -4.30, WL + .02)); CY = -.32; cr.rotation_mode = "XYZ"; cr.scale = (-1, 1, 1); B = Geo(); things.canoe(B, r); 
for o in B.build(W, mt, "L canoe ").values(): o.parent = cr
wig(cr, "rotation_euler", 0, lambda t: math.radians(2.0) * math.sin(W_W * t + .4) + math.radians(.7) * math.sin(2.9 * t)); wig(cr, "rotation_euler", 1, lambda t: -math.radians(2.2) + math.radians(1.1) * math.sin(W_W * t - .9)); wig(cr, "rotation_euler", 2, lambda t: CY + math.radians(.6) * math.sin(.9 * t)); wig(cr, "location", 2, lambda t: (WL + .05 + .045 * math.sin(W_W * t - 1.2)) * S)
B = Geo(); bw = np.array([.72, -3.28]); st_ = on(1.62, -2.15, .0); B.tube("wood", [st_ - [0, 0, .3], st_ + [-.06, .05, .42]], .045, 9, TIMB); B.tube("rope", np.stack([st_ + [.055 * np.cos(q), .055 * np.sin(q), .22 + .006 * q] for q in np.linspace(0, 16, 40)]), .016, 5, (.62, .50, .32)); B.tube("rope", curve([st_ + [.05, 0, .26], on(1.56, -2.50, .03), on(1.28, -2.85, .06), [1.20, -3.36, WL + .62]], 26), .016, 5, (.62, .50, .32)); B.build(W, mt, "L mooring ")
# message bottle and a wreath-free float: bobbing with the real wave under it
bo = empty("bottle", (-1.05, -5.15, WL)); B = Geo(); things.bottle(B); [setattr(o, "parent", bo) for o in B.build(W, mt, "L bottle ").values()]; bo.scale = (1.35,) * 3; wig(bo, "location", 2, lambda t: (WL + .02 + wave(-1.05, -5.15, t)) * S); wig(bo, "rotation_euler", 1, lambda t: -.30 + .22 * math.sin(W_W * t + .8)); wig(bo, "rotation_euler", 2, lambda t: .5 + .20 * math.sin(.7 * t)); wig(bo, "location", 0, lambda t: (-1.05 + .06 * math.sin(.8 * t)) * S)
# crab walks along the wet edge with its red ball
cb = empty("crab", (0, 0, 0)); B = Geo(); things.crab(B); [setattr(o, "parent", cb) for o in B.build(W, mt, "L crab ").values()]; cb.scale = (1.15,) * 3; cx = lambda t: -2.15 + .40 * min(max(t - 23.2, 0), 6.5) + .02 * math.sin(6 * t)
def cy(x): y0 = np.linspace(-4.5, -1.5, 200); return float(np.interp(.42, shore(0 * y0 + x, y0), y0))
KC = np.r_[0, np.arange(22.8, 30.2, .1)]; wig(cb, "location", 0, lambda t: cx(t) * S, KC); wig(cb, "location", 1, lambda t: cy(cx(t)) * S, KC); wig(cb, "location", 2, lambda t: (float(land0(cx(t), cy(cx(t)))) + .01 + .012 * abs(math.sin(11 * t))) * S, KC); wig(cb, "rotation_euler", 1, lambda t: .05 * math.sin(11 * t) * (23.2 < t < 29.7), KC)
for ph in (0, 1):
    B = Geo()
    for sd in (-1, 1):
        for i in range(ph, 4, 2): yy = -.06 + i * .05; B.tube("shiny", curve([[sd * .14, yy, .12], [sd * .27, yy * 1.7 - .01, .21], [sd * .36, yy * 2.2, .0]], 9), np.linspace(.022, .007, 9), 6, (.55, .11, .03))
    o = B.build(W, mt, f"L crab legs {ph} ")["shiny"]; o.parent = cb; wig(o, "rotation_euler", 1, lambda t: .11 * math.sin(11 * t + ph * pi) * (23.2 < t < 29.7), KC); wig(o, "location", 0, lambda t: .030 * S * math.cos(11 * t + ph * pi) * (23.2 < t < 29.7), KC)
# hammock between the palms
A_ = np.array([np.interp(z0 + 1.75, HC[:, 2], HC[:, i]) for i in range(3)]); B_ = np.array([np.interp(z1 + 1.75, PC[:, 2], PC[:, i]) for i in range(3)]); LH = np.linalg.norm(B_ - A_); e = (B_ - A_) / LH; X_ = e; Y_ = unit(np.cross([0, 0, 1], e)); Z_ = np.cross(X_, Y_); hb = empty("hammock frame", A_); hb.rotation_euler = Matrix(np.stack([X_, Y_, Z_], 1).tolist()).to_euler(); hs = empty("hammock swing", par=hb); B = Geo(); u = np.linspace(0, 1, 60); v = np.linspace(-1, 1, 25); hw_ = .55 * np.sin(np.clip(u, .02, .98) * pi) ** .45; X = LH * (.17 + .66 * u); zc = -.62 - .50 * np.sin(u * pi) ** .9
P = np.stack([np.broadcast_to(X[:, None], (60, 25)), np.outer(hw_, np.sin(v * 1.35)), zc[:, None] + np.outer(np.sin(u * pi) ** .5, (1 - np.cos(v * 1.35)) * .52)], -1); st_c = np.array([(.72, .09, .06), (.92, .84, .66), (.04, .38, .42), (.92, .84, .66), (.90, .50, .06)])[(np.arange(25) // 2) % 5]; B.grid("cloth", P, np.broadcast_to(st_c[None], (60, 25, 3)).reshape(-1, 3)); B.grid("cloth", (P - [0, 0, .012])[:, ::-1], np.broadcast_to(st_c[None, ::-1], (60, 25, 3)).reshape(-1, 3))
for en, xe, sg in ((0, .10, 1), (-1, LH - .10, -1)): kn = np.array([X[en] - sg * .42, 0, zc[en] + .28]); B.tube("rope", [(xe, 0, 0), kn], .018, 6, (.60, .48, .30)); [B.tube("rope", [kn, P[en, j]], .007, 4, (.70, .60, .42)) for j in range(0, 25, 2)]
for i in range(0, 60, 2):
    for j in (0, 24): B.tube("rope", [P[i, j], P[i, j] + [0, np.sign(j - 12) * .01, -.11]], [.008, .012], 4, (.92, .84, .66))
B.blob("cloth", P[13, 12] + [0, 0, .09], (.17, .28, .085), (.86, .80, .68), 14, .06, 2); uu = np.linspace(0, 1, 20); BL = P[30:52, 3:22] + np.array([0, 0, .035]) + (.05 * np.sin(np.arange(22) * .9)[:, None, None] * np.array([0, 0, 1.0])); B.grid("cloth", BL, (.50, .035, .035)); B.box("cloth", P[23, 13] + [0, 0, .05], (.16, .22, .03), Rz(.4) @ Rx(.1), .004, (.06, .14, .34)); [setattr(o, "parent", hs) for o in B.build(W, mt, "L hammock ").values()]; wig(hs, "rotation_euler", 0, lambda t: math.radians(5 + 14 * math.exp(-max(t - 22, 0) / 9)) * math.sin(2 * pi * (t - 22) / 2.7))
B = Geo(); [B.tube("rope", np.stack([C_ + [(.19 if C_ is A_ else .16) * np.cos(q), (.19 if C_ is A_ else .16) * np.sin(q), .02 * np.sin(q) + .010 * q - .03] for q in np.linspace(0, 18, 50)]), .018, 5, (.60, .48, .30)) for C_ in (A_, B_)]; B.build(W, mt, "L hammock knots "); say("hammock")
# gulls: three on the posts, one looks round; two in the air
B = Geo(); tops = [(np.asarray(p) + [0, 0, .005]) for p in JT]; things.gull(B, tops[12], 2.4); things.gull(B, tops[5], -2.0, 1.05); B.build(W, mt, "L gull "); ge = empty("gull 3", tops[9]); B = Geo(); things.gull(B, np.zeros(3), 0.0); [setattr(o, "parent", ge) for o in B.build(W, mt, "L gull three ").values()]; key(ge, "rotation_euler", [(0, 2.9), (24.6, 2.9), (25.0, 2.2), (26.1, 2.2), (26.5, 3.3), (28.2, 3.3), (28.7, 2.6), (60, 2.6)], 2)
def flyer(i, c, R_, zz, w, p0, dirn=1, sc=1.0):
    e = empty(f"flyer {i}"); e.scale = (sc,) * 3; B = Geo(); B.blob("feather", (0, 0, 0), (.115, .42, .105), (.90, .90, .88), 14); B.blob("feather", (0, .36, .05), (.075, .11, .075), (.92, .92, .90), 10); V, F = polytube([(0, .44, .045), (0, .50, .04), (0, .54, .02)], [.024, .017, .004], 7); B.add("shiny", V, F, (.88, .50, .04)); leafs(B, "feather", np.zeros((5, 3)) + [0, -.34, .02], np.array([[k_ * .16, -1, 0] for k_ in (-2, -1, 0, 1, 2)]), .30, .055, (0, 0, 1), 0, (.92, .92, .92), 0, 4, 0); [setattr(o, "parent", e) for o in B.build(W, mt, f"L flyer {i} ").values()]
    fl = lambda t: .30 * math.sin(2 * pi * 1.35 * t + i) * (.5 + .5 * math.sin(.9 * t + i * 2)) + .16
    for sd in (-1, 1):
        a = empty(f"wing {i} {sd}", (sd * .07, .06, .05), e); u = np.linspace(0, 1, 12); ch = np.interp(u, [0, .35, .7, 1], [.30, .30, .21, .03]); xx = sd * u * 1.15; yf = .10 + .10 * np.sin(u * pi * .8) - .22 * u ** 2; P = np.stack([np.stack([xx, yf, .10 * np.sin(u * pi * .9)], -1), np.stack([xx, yf - ch * .5, .10 * np.sin(u * pi * .9) + .025], -1), np.stack([xx, yf - ch, .10 * np.sin(u * pi * .9) - .01], -1)], 1); cc = np.where((u > .84)[:, None, None], (.04, .04, .05), np.where((np.arange(3) == 2)[None, :, None], (.86, .86, .86), (.50, .54, .59))) * np.ones((12, 3, 3)); o = Geo(); o.grid("feather", P if sd < 0 else P[:, ::-1], (cc if sd < 0 else cc[:, ::-1]).reshape(-1, 3)); o = o.build(W, mt, f"L wing {i} {sd} ")["feather"]; o.parent = a; wig(a, "rotation_euler", 1, lambda t: -sd * fl(t), np.r_[0, np.arange(22, 31, .07), np.arange(31, 60, .11)])
    an = lambda t: p0 + dirn * w * (t - 24); wig(e, "location", 0, lambda t: (c[0] + R_ * math.cos(an(t))) * S); wig(e, "location", 1, lambda t: (c[1] + R_ * .8 * math.sin(an(t))) * S); wig(e, "location", 2, lambda t: (zz + .35 * math.sin(.8 * t + i)) * S); wig(e, "rotation_euler", 2, lambda t: math.atan2(.8 * dirn * math.cos(an(t)), -dirn * math.sin(an(t))) - pi / 2 + 2 * pi * (0 if math.atan2(.8 * dirn * math.cos(an(t)), -dirn * math.sin(an(t))) > (dirn * 0 - pi) else 0) if False else yaw_(an(t), dirn)); wig(e, "rotation_euler", 1, lambda t: -dirn * .38 + .06 * math.sin(1.1 * t))
def yaw_(a, d): return a + (0 if d > 0 else pi) + (0.0)                                                      # on a circle the heading is a quarter turn ahead of the angle; the birds look along +y
flyer(0, (-5.4, 1.2), 2.7, 6.9, .55, 2.2, 1); flyer(1, (-4.9, 1.8), 3.3, 8.3, .47, 4.4, 1, .9); say("birds")
# ---- fish: one mesh per swarm, its first points are the path ----
def proto(L_, hi, wd, cf, **kw):
    B = Geo(); reef.fish(B, L_, hi, wd, cf, **kw); V, F, C, n0 = [], [], [], 0
    for d in B.b.values(): V += d["V"]; C += d["C"]; F += [f + n0 for f in d["F"]]; n0 += d["n"]
    return np.concatenate(V), F, np.concatenate(C)
def swarm(name, items, T, P, freq=3.2, amp=.085):
    """items: (V, F, C, length, offset, delay, scale, phase). The path P(T) is evenly spaced in time"""
    dt = T[1] - T[0]; N_ = len(T); tg = unit(np.gradient(P, axis=0) * [1, 1, .55]); G_ = Geo(); LP, OF, DE, BT, PH, AM = [np.zeros((N_, 3))], [np.zeros((N_, 3))], [np.zeros(N_)], [np.zeros(N_)], [np.zeros(N_)], [np.zeros(N_)]; G_.add("fish", P, [np.zeros((0, 4), int)], (0, 0, 0), 0)
    for V, F, C, L_, off, de, sc, ph in items: n = len(V); G_.add("fish", V * sc, [f for f in F], C[:, :3], 0); LP.append(V * sc); OF.append(np.repeat(np.asarray(off, float)[None], n, 0)); DE.append(np.full(n, de)); BT.append(np.clip(.5 - V[:, 1] / L_, 0, 1.3)); PH.append(np.full(n, ph)); AM.append(np.full(n, L_ * sc))
    o = G_.build(W, mt, f"L {name} ")["fish"]; me = o.data; assert len(me.vertices) == sum(map(len, LP)), name; fattr(me, "lp", np.concatenate(LP) * S, "FLOAT_VECTOR"); fattr(me, "off", np.concatenate(OF) * S, "FLOAT_VECTOR"); tt = np.zeros((len(me.vertices), 3)); tt[:N_] = tg; fattr(me, "tg", tt, "FLOAT_VECTOR"); [fattr(me, k_, np.concatenate(v_)) for k_, v_ in (("de", DE), ("bt", BT), ("ph", PH), ("am", AM))]
    g, q, L, m_, at, gi, go, sec = nodes(name, o); fr = m_("MINIMUM", m_("MAXIMUM", m_("DIVIDE", m_("SUBTRACT", m_("SUBTRACT", sec, at("de")), float(T[0])), float(dt)), 0.0), float(N_ - 2) - .001); i0 = m_("FLOOR", fr); fa = m_("SUBTRACT", fr, i0); pos = q("GeometryNodeInputPosition").outputs[0]; tan = at("tg", "FLOAT_VECTOR")
    def smp(val, idx): n_ = q("GeometryNodeSampleIndex"); n_.data_type = "FLOAT_VECTOR"; n_.domain = "POINT"; L(gi, n_.inputs["Geometry"]); L(val, n_.inputs["Value"]); L(idx, n_.inputs["Index"]); return n_.outputs[0]
    def lerp(val): a = smp(val, i0); b = smp(val, m_("ADD", i0, 1.0)); return vec(q, L, "ADD", a, vec(q, L, "SCALE", vec(q, L, "SUBTRACT", b, a), sc=fa))
    c = lerp(pos); f = vec(q, L, "NORMALIZE", lerp(tan)); rt = vec(q, L, "NORMALIZE", vec(q, L, "CROSS_PRODUCT", f, (0, 0, 1))); up = vec(q, L, "CROSS_PRODUCT", rt, f); lx, ly, lz = xyz_(q, L, at("lp", "FLOAT_VECTOR")); bt = at("bt")
    wg = m_("MULTIPLY", m_("MULTIPLY", m_("MULTIPLY", m_("ADD", .10, m_("MULTIPLY", bt, bt)), at("am")), amp * S), m_("SINE", m_("ADD", at("ph"), m_("SUBTRACT", m_("MULTIPLY", sec, 2 * pi * freq), m_("MULTIPLY", bt, 4.2)))))
    p = vec(q, L, "ADD", vec(q, L, "ADD", c, at("off", "FLOAT_VECTOR")), vec(q, L, "ADD", vec(q, L, "SCALE", rt, sc=m_("ADD", lx, wg)), vec(q, L, "ADD", vec(q, L, "SCALE", f, sc=ly), vec(q, L, "SCALE", up, sc=lz)))); sp = q("GeometryNodeSetPosition"); L(gi, sp.inputs["Geometry"]); L(p, sp.inputs["Position"]); cm = q("FunctionNodeCompare"); cm.data_type = "INT"; cm.operation = "GREATER_EQUAL"; k_ = [i_ for i_ in cm.inputs if i_.enabled]; L(q("GeometryNodeInputIndex").outputs[0], k_[0]); k_[1].default_value = N_; L(cm.outputs[0], sp.inputs["Selection"]); L(sp.outputs[0], go); return o
def path(P, T, dt=.05, t1=60.5, loop=None):
    """smooth way through the points at the given seconds, evenly spaced in time"""
    t = np.arange(20, t1, dt); T = np.asarray(T, float); P = np.asarray(P, float); m = np.gradient(P, T, axis=0); i = np.clip(np.searchsorted(T, t, "right") - 1, 0, len(T) - 2); h = (T[i + 1] - T[i])[:, None]; u = np.clip((t - T[i]) / (T[i + 1] - T[i]), 0, 1)[:, None]; return t, (2*u**3 - 3*u**2 + 1) * P[i] + (u**3 - 2*u**2 + u) * h * m[i] + (-2*u**3 + 3*u**2) * P[i + 1] + (u**3 - u**2) * h * m[i + 1]
def free(name, t, P, off, de, k1=.55, a=23.8, b=28.2):
    """how much room the swarm has to ground and glass during its four seconds"""
    m1 = m2 = 9
    for o_, d_ in zip(off, de): j = (t > a - d_) & (t < b - d_); Q = P[j] + o_; m1 = min(m1, float((Q[:, 2] - land0(Q[:, 0], Q[:, 1])).min())); m2 = min(m2, float((RG - np.linalg.norm(Q, axis=1)).min())); m3 = float((WL - Q[:, 2]).min())
    print("ROOM", name, "ground", round(m1, 2), "glass", round(m2, 2), flush=True)
rf = np.random.default_rng(77)
# the school that turns as one
ns = 230; V, F, C = proto(.52, .165, .075, reef.c_school, fork=.95, tail=.26, dors=.5); of = rf.normal(0, 1, (ns * 4, 3)); of = of[np.linalg.norm(of, axis=1) < 1.9]; keep_ = []
for o_ in of * [1.05, .30, .52]:
    if all(np.linalg.norm((o_ - k_) * [.7, 1.6, 1.5]) > .30 for k_ in keep_): keep_.append(o_)
    if len(keep_) == ns: break
of = np.array(keep_); de = .10 + .10 * of[:, 0] / 2 * -1 + rf.normal(0, .015, len(of)); t, P = path([(9.0, -6.2, -4.9), (6.6, -8.1, -5.1), (3.6, -9.25, -5.7), (1.0, -9.55, -6.0), (.35, -8.9, -5.6), (1.5, -8.7, -5.2), (4.9, -8.7, -4.5), (7.4, -7.0, -4.3), (8.6, -5.0, -4.7), (9.0, -6.2, -4.9), (6.6, -8.1, -5.1), (3.6, -9.25, -5.7), (1.3, -9.55, -6.1), (.45, -9.0, -5.5), (1.6, -9.0, -4.75), (4.6, -8.7, -4.3), (7.4, -7.0, -4.3)], [20, 22.6, 24.2, 25.4, 25.8, 26.2, 27.9, 30.5, 34, 38, 41, 43, 44.5, 45.2, 46, 49, 60]); free("school", t, P, of, de); swarm("school", [(V, F, C, .52, o_, d_, rf.uniform(.82, 1.12), rf.uniform(0, 6.3)) for o_, d_ in zip(of, de)], t, P)
def hover(c, a, n, k): """a small endless wander"""; t = np.arange(20, 60.5, .05); r_ = np.random.default_rng(k); f = r_.uniform(.5, .9, 3); p = r_.uniform(0, 6.3, 3); return t, np.asarray(c, float) + np.stack([a[i] * (np.sin(f[i] * t + p[i]) + .3 * np.sin(2.1 * f[i] * t + p[i] * 2)) for i in range(3)], -1)
def one(name, pr, L_, c, a, k, sc=1.0): t, P = hover(c, a, 1, k); free(name, t, P, [np.zeros(3)], [0]); swarm(name, [(*pr, L_, np.zeros(3), 0.0, sc, k)], t, P, 1.9)
cl = proto(.30, .21, .085, reef.c_clown, fork=.05, tail=.20); ap = on(*AN[0], .55); one("clown a", cl, .30, ap + [-.10, -.22, .12], (.26, .16, .10), 1); one("clown b", cl, .30, ap + [.28, .05, .30], (.24, .14, .10), 2, .8); one("clown c", cl, .30, on(*AN[1], .55) + [0, -.1, .1], (.22, .14, .08), 3, .85)
ag = proto(.62, .36, .060, reef.c_angel, fork=.10, tail=.18, dors=1.6); one("angel a", ag, .62, (5.0, -8.9, -6.6), (.9, .25, .35), 4); one("angel b", ag, .62, (-5.9, -8.2, -5.5), (.8, .22, .35), 5, .95); tn = proto(.42, .24, .065, reef.c_tang, fork=.35, tail=.20, dors=.9)
for i, (c, n) in enumerate((((-6.6, -7.3, -4.3), 7), ((6.7, -7.6, -5.9), 6))): t, P = hover(c, (1.0, .22, .30), 1, 11 + i); of = rf.normal(0, .42, (n, 3)) * [1.4, .5, .8]; free(f"tangs {i}", t, P, of, np.zeros(n)); swarm(f"tangs {i}", [(*tn, .42, o_, rf.uniform(-.1, .1), rf.uniform(.8, 1.1), rf.uniform(0, 6)) for o_ in of], t, P, 2.2)
at_ = proto(.20, .17, .08, reef.c_anthias, fork=.9, tail=.30, dors=1.0)
for i, (c, n) in enumerate((((4.9, -7.6, -4.6), 34), ((-4.0, -8.7, -7.4), 30), ((-7.4, -5.9, -3.9), 22))): t, P = hover(c, (.45, .18, .16), 1, 21 + i); of = rf.normal(0, .40, (n, 3)) * [1.5, .55, .8]; free(f"anthias {i}", t, P, of, np.zeros(n)); swarm(f"anthias {i}", [(*at_, .20, o_, rf.uniform(-.25, .25), rf.uniform(.7, 1.15), rf.uniform(0, 6)) for o_ in of], t, P, 3.4)
say("fish")
# ---- the turtle rises ----
tu = empty("turtle"); tu.rotation_mode = "XYZ"; tu.scale = (1.5,) * 3; FP = reef.turtle(W, mt, tu); tt_, tp_ = path([(-5.6, -8.6, -8.0), (-4.6, -9.3, -7.4), (-3.6, -9.6, -6.6), (-2.7, -9.5, -5.7), (-2.0, -9.1, -4.8), (-1.6, -8.4, -4.0), (-1.9, -7.7, -3.6), (-3.0, -7.4, -3.55), (-4.4, -7.7, -3.7), (-5.0, -8.6, -4.0), (-4.2, -9.4, -4.2), (-3.0, -9.5, -4.2), (-2.0, -9.0, -4.1), (-2.2, -8.0, -3.8), (-3.4, -7.7, -3.7)], [20, 23, 24.4, 25.7, 27, 28.6, 30, 32.5, 35.5, 39, 43, 47, 51, 56, 60.6]); free("turtle", tt_, tp_, [np.zeros(3)], [0]); tv = np.gradient(tp_, tt_, axis=0); ty = np.unwrap(np.arctan2(tv[:, 1], tv[:, 0])) - pi / 2; tx = np.arctan2(tv[:, 2], np.hypot(tv[:, 0], tv[:, 1])); f_ = lambda A: (lambda t: float(np.interp(t, tt_, A))); w_t = 2 * pi / 2.5
for i in range(3): wig(tu, "location", i, f_(tp_[:, i] * S + (.045 * S * np.sin(w_t * tt_ + .6) if i == 2 else 0)))
wig(tu, "rotation_euler", 2, f_(ty)); wig(tu, "rotation_euler", 0, lambda t: float(np.interp(t, tt_, tx)) * .8 + .05 * math.sin(w_t * t)); wig(tu, "rotation_euler", 1, lambda t: .30 * math.sin(.55 * t + .8))
for o, sd, fr_ in FP:
    if fr_: wig(o, "rotation_euler", 1, lambda t: -sd * (.10 + .62 * math.sin(w_t * t))); wig(o, "rotation_euler", 0, lambda t: .42 * math.cos(w_t * t)); wig(o, "rotation_euler", 2, lambda t: -sd * (.10 + .20 * math.cos(w_t * t)))
    else: wig(o, "rotation_euler", 1, lambda t: -sd * (.05 + .14 * math.sin(w_t * t + 1.0))); o.rotation_euler[2] = sd * .75
say("turtle")
# bubbles: from the clam, the chest, the sand. Every one climbs its own column and starts again
B = Geo(); PB = []; sr = [(-3.1, -9.9, -6.4)] + [tuple(on(*CLAM, .3)), tuple(on(*CH, .5)), tuple(on(3.4, -9.0, .1)), tuple(on(-5.2, -6.6, .1))]
for i in range(130): c = np.array(sr[i % len(sr)]) + rf.normal(0, .06, 3); rr = rf.uniform(.016, .055); B.blob("bubble", (0, 0, 0), rr, (1, 1, 1), 6); n_ = 12 * 7; PB.append((n_, c, rf.random(), rf.uniform(.55, .85), rf.uniform(0, 6.3)))
o = B.build(W, mt, "L ")["bubble"]; o.visible_shadow = False; rp = lambda f: np.concatenate([np.repeat(np.atleast_2d(np.asarray(f(b), float)), b[0], 0) for b in PB]); fattr(o.data, "c", rp(lambda b: b[1]) * S, "FLOAT_VECTOR"); [fattr(o.data, k_, rp(lambda b: b[j]).ravel()) for k_, j in (("p0", 2), ("sp", 3), ("ph", 4))]; fattr(o.data, "H", rp(lambda b: WL - .03 - b[1][2]).ravel())
g, q, L, m_, at, gi, go, sec = nodes("bubbles", o); H = at("H"); fr = m_("FRACT", m_("ADD", at("p0"), m_("DIVIDE", m_("MULTIPLY", sec, at("sp")), H))); zz = m_("MULTIPLY", fr, H); en = m_("MULTIPLY", m_("MINIMUM", 1.0, m_("MULTIPLY", fr, 14.0)), m_("MINIMUM", 1.0, m_("MULTIPLY", m_("SUBTRACT", 1.0, fr), 30.0))); sc_ = m_("MULTIPLY", en, m_("ADD", .7, m_("MULTIPLY", fr, .6))); dr = comb(q, L, m_("MULTIPLY", m_("MULTIPLY", .10 * S, m_("SINE", m_("ADD", at("ph"), m_("MULTIPLY", zz, 2.6)))), m_("ADD", .3, fr)), m_("MULTIPLY", .07 * S, m_("SINE", m_("ADD", at("ph"), m_("MULTIPLY", zz, 3.1)))), m_("MULTIPLY", zz, S)); p = vec(q, L, "ADD", vec(q, L, "SCALE", q("GeometryNodeInputPosition").outputs[0], sc=sc_), vec(q, L, "ADD", at("c", "FLOAT_VECTOR"), dr)); sp = q("GeometryNodeSetPosition"); L(gi, sp.inputs["Geometry"]); L(p, sp.inputs["Position"]); L(sp.outputs[0], go)
# shafts of light under the surface
B = Geo()
for i, x in enumerate((-7.6, -3.4, .2, 1.6, 6.3)): y = rf.uniform(-9.6, -6.4) * (1 if abs(x) < 5 else .72); L_ = rf.uniform(3.6, 6.2); w0, w1 = rf.uniform(.12, .32), rf.uniform(.6, 1.2); a = np.linspace(0, 2 * pi, 28, endpoint=False); t = np.linspace(0, 1, 16); c = np.stack([x - .40 * L_ * t, y - .10 * L_ * t, WL - .04 - L_ * .92 * t], -1); w_ = w0 + (w1 - w0) * t; P = np.stack([c[None, :, 0] + np.outer(np.cos(a), w_), c[None, :, 1] + np.outer(np.sin(a), w_ * .6), np.broadcast_to(c[:, 2], (28, 16))], -1); l_ = np.linalg.norm(P, axis=-1); P = P * np.minimum(1, (RG - .06) / l_)[..., None]; al = np.sin(np.clip(t * .97 + .10, 0, 1) * pi) ** .8 * np.interp(t, [0, .1, 1], [.6, 1, .25]); B.grid("shaft", P, (.26, .85, .78), np.broadcast_to(al, (28, 16)).ravel(), close=True)
o = B.build(W, mt, "L ")["shaft"]; o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
# ---- lamps ----
T0 = ON
def warm(o, v, a=0.0, d=1.0): key(o, "energy", [(0, a), (T0, a), (T0 + .12, a + .14 * (v - a)), (T0 + .36, a + .62 * (v - a)), (T0 + .80, v)])
def steady(l):
    """the same strength near and far"""
    d = l.data; d.use_nodes = True; t = d.node_tree; em = t.nodes.get("Emission") or t.nodes.new("ShaderNodeEmission"); f = t.nodes.new("ShaderNodeLightFalloff"); f.inputs["Strength"].default_value = 1.0; t.links.new(f.outputs["Constant"], em.inputs["Strength"]); o_ = t.nodes.get("Light Output") or t.nodes.new("ShaderNodeOutputLight"); t.links.new(em.outputs[0], o_.inputs[0])
su = lamp("KEYLIGHT lagoon sun", W, np.array([7.6, 9.2, WL + .4]) * S, 0, (1.0, .60, .30), .010, "SPOT"); su.data.spot_size = math.radians(155); su.data.spot_blend = .35; su.rotation_euler = Vector((8.6, 12.2, 3.6)).normalized().to_track_quat("Z", "Y").to_euler(); steady(su); warm(su.data, SUN_, 0, 1.3); su.visible_camera = False; su.visible_glossy = False; key(su, "location", [(0, (WL + .25) * S), (25.2, (WL + .60) * S), (26.1, (WL + 4.6) * S), (28.0, (WL + 6.2) * S), (60, (WL + 6.6) * S)], 2)
wa = lamp("KEYLIGHT lagoon water", W, np.array([0, -7.4, WL - .30]) * S, 0, (.50, 1.0, .88), kind="AREA"); wa.data.shape = "ELLIPSE"; wa.data.size = 17 * S; wa.data.size_y = 7.0 * S; wa.visible_camera = False; wa.visible_glossy = False; wa.visible_transmission = False; warm(wa.data, WAT_, WAT_ * .02); key(wa, "location", [(0, 8.5 * S), (ON, 8.5 * S), (ON + .50, 0.0)], 0); key(wa.data, "size", [(0, 4 * S), (ON, 4 * S), (ON + .52, 17 * S)])
gl = lamp("KEYLIGHT lagoon glow", W, (0, 0, 0), 0, COL["lagoon"], .7915); warm(gl.data, GLO_); gl.visible_camera = False; gl.visible_glossy = False; gl.visible_transmission = False      # a ball of light between dome and glass: only the glass, the cap and the twigs outside get it

df = lamp("L before dawn", W, np.array([0, -10.6, -4.3]) * S, .80, (.50, .74, 1.0), kind="AREA"); df.data.shape = "ELLIPSE"; df.data.size = 10 * S; df.data.size_y = 3.6 * S; df.rotation_euler = (math.radians(78), 0, 0); df.visible_camera = False; df.visible_glossy = False; df.visible_transmission = False; key(df.data, "energy", [(0, .80), (ON, .80), (ON + .8, .28)])      # cold light that already lies on the reef before the sun
lb = empty("hut lantern", Rz(HY) @ np.array([.38, -2.45, 1.62]) + HP); B = Geo(); lantern(B, 0, .85); [setattr(o, "parent", lb) for o in B.build(W, mt, "L lantern ").values()]; wig(lb, "rotation_euler", 0, lambda t: .07 * math.sin(2.3 * t)); wig(lb, "rotation_euler", 1, lambda t: .10 * math.sin(1.7 * t + 1)); l = lamp("L hut lantern", W, np.array([0, -.02, -.38]) * S, .42, WARM, .004); l.parent = lb; l.visible_camera = False
B = Geo(); B.tube("wood", [Rz(HY) @ np.array([.38, -2.45, 1.70]) + HP, Rz(HY) @ np.array([.38, -1.4, 2.3]) + HP], .02, 5, TIMB); B.build(W, mt, "L lantern hook ")
l = lamp("L star", W, (reef_star + [0, -.55, -.1]) * S, .22, (1.0, .66, .40), .012); l.visible_camera = False; l = lamp("L palm lights", W, np.array([-1.35, -.35, z0 + 1.5]) * S, .34, (1.0, .50, .30), .02); l.visible_camera = False; l = lamp("L hut room", W, (Rz(HY) @ np.array([-.2, -.2, 1.5]) + HP) * S, .26, (1.0, .52, .22), .02); l.visible_camera = False; say("lamps")
