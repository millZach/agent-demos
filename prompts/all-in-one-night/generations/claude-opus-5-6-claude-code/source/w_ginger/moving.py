# everything that moves, lamps and the night (runs inside build.py)
TON = T_ON[2]; rn = lambda t, f, k: float(pn(np.array([[t * f, k * 3.1, 0]]), 1.0, k)[0])
bag_objects(None, MAT, W); say("static meshes")
def obj(name, build, M=np.eye(4)):
    """separate thing with its pivot at M"""
    keep = dict(Bag.all); Bag.all.clear(); build(); L = bag_objects(None, MAT, W, name + " "); Bag.all.update(keep); e = bpy.data.objects.new(name, None); W.objects.link(e); e.matrix_world = Matrix(np.asarray(M).tolist()); e.empty_display_size = .01
    for o in L: o.parent = e
    e.rotation_mode = "XYZ"; return e
def keysf(o, path, f, times, idx=-1):
    for t in times:
        v = f(t)
        if idx >= 0: getattr(o, path)[idx] = v
        else: setattr(o, path, v)
        o.keyframe_insert(path, index=idx, frame=t * FPS)
ALLT = np.r_[np.arange(0, 6, .5), np.arange(6, 14, .1), np.arange(14, 56.1, .35)]
def swing(o, amp, f, k, axis=1): b = o.rotation_euler[axis]; keysf(o, "rotation_euler", lambda t: b + amp * (math.sin(2 * math.pi * f * t + k) * (.75 + .5 * rn(t, .4, 3 + int(k * 7))) + .3 * rn(t, .9, 5 + int(k * 5))), ALLT, axis)
# lanterns on the liquorice posts, amber sweets
for i, (M, lit, d) in enumerate(LAMPS):
    def b_(lit=lit, d=d): pipe(B("candy"), [(0, 0, .0005), (0, 0, -.0045)], .0006, 5, c=BLACK); revolve(B("candy"), [(0, -.0040), (.0050, -.0050), (.0056, -.0062), (0, -.0062)], 12, c=BLACK); revolve(B("amber"), [(0, -.0060), (.0046, -.0062), (.0058, -.0105), (.0050, -.0150), (.0026, -.0172), (0, -.0175)], 16, c=(lit * 1.0, d, .75), e=.02); blob(B("icing"), (0, 0, -.0036), (.0050, .0050, .0018), 10, .2)
    e = obj(f"lantern {i}", b_, M); swing(e, .10, .62 + .05 * i, i * 1.7, 1)
# baker's pretzel sign
def b_():
    for x in (-.007, .007): pipe(B("candy"), [(x, 0, 0), (x * .9, 0, -.006)], .0005, 5, c=BLACK)
    t = np.linspace(0, 1, 60); P = np.array([(.004, -.031), (.012, -.024), (.0155, -.014), (.009, -.0065), (.001, -.014), (-.006, -.025), (-.0095, -.030)]); P = np.concatenate([P[::1] * [1, 1]]); C1 = curve(P, 9); C2_ = C1 * [-1, 1]
    for q in (C1, C2_): pipe(B("candy"), np.c_[q[:, 0], .0006 * np.sign(q[0, 0]) + 0 * q[:, 0], q[:, 1]], .0025, 11, c=(.24, .080, .018), noise=.10)
    pipe(B("candy"), [(-.005, 0, -.031), (0, 0, -.0335), (.005, 0, -.031)], .0026, 11, c=(.24, .080, .018))
    for _ in range(26): q = C1[int(RNG.integers(len(C1)))] * [RNG.choice([-1, 1]), 1]; put(B("crystal"), CRY[0], T(q[0], -.0026, q[1]) @ rot() @ Sc(.0011), (.86, .86, .86))
sign = obj("pretzel sign", b_, SIGN @ Rz(.35)); swing(sign, .15, .7, .4, 1)
# bell in the belfry
def b_(): revolve(B("gold"), [(0, 0), (.0035, -.0005), (.0055, -.004), (.0064, -.012), (.0092, -.0175), (.0096, -.019), (.0080, -.0185), (.005, -.010), (0, -.008)], 28); blob(B("gold"), (0, 0, -.0195), .0022, 9, .02)
bell = obj("bell", b_, CM @ T(0, .044, .2795)); swing(bell, .16, .8, 0., 1)
pc = [CM @ np.array([x, .044, .281, 1]) for x in (-.030, .030)]
# weather vane: a cockerel of tin
def b_():
    o = np.array([(-.020, .004), (-.016, .012), (-.018, .020), (-.010, .017), (-.005, .010), (.002, .009), (.006, .015), (.0075, .021), (.009, .0185), (.011, .021), (.0125, .0180), (.0135, .0165), (.0165, .0150), (.0125, .0140), (.011, .006), (.004, .001), (-.004, .0005), (-.012, .001)]); slab(B("gold"), o, frame((0, 0, .002), (1, 0, 0), (0, 0, 1), (0, -1, 0)), .0016, .0011, back=True, wob=0, rough=.0001); pipe(B("gold"), [(-.022, 0, 0), (0, 0, 0), (.024, 0, 0)], .0008, 6); pipe(B("gold"), [(.024, 0, 0), (.031, 0, 0)], [.0030, .0002], 6); blob(B("gold"), (0, 0, 0), .0020, 8, .02)
vane = obj("weather vane", b_, VANE); keysf(vane, "rotation_euler", lambda t: -.55 + .62 * math.sin(.62 * t + .4) + .34 * math.sin(1.43 * t + 1.9) + .30 * rn(t, .5, 9), ALLT, 2)
# clock hands: five to twelve, one step a second
def hand(L_, r): return lambda: (pipe(B("matt"), [(0, -L_ * .18, 0), (0, 0, 0), (0, L_ * .7, 0), (0, L_, 0)], [r, r * 1.2, r, r * .4], 8, flat=.5, noise=.05, c=(.035, .012, .007)), blob(B("candy"), (0, 0, .0008), .0018, 10, .02, c=RED))
hh = obj("hour hand", hand(.0115, .0012), HANDS @ Rz(math.radians(3))); hm = obj("minute hand", hand(.0180, .0010), HANDS @ T(0, 0, .0012)); hm.rotation_mode = "XYZ"; hm.matrix_basis = Matrix((HANDS @ T(0, 0, .0012)).tolist())
piv = obj("clock pivot", lambda: pearl((0, 0, 0), .0008, RED), HANDS @ T(0, 0, .0012)); hm.parent = piv; hm.matrix_basis = Matrix.Identity(4); hm.matrix_parent_inverse = Matrix.Identity(4)
for i in range(0, 57): a0 = -math.radians(6 * (i - 13) + 360 * 0); [setattr(hm, "rotation_euler", (0, 0, a0 - math.radians(6) * q)) or hm.keyframe_insert("rotation_euler", index=2, frame=(i + dt) * FPS) for dt, q in ((0, 0), (.06, .55), (.12, 1.12), (.19, .95), (.27, 1.0), (.98, 1.0))]
# two skaters on the pond
def skater(k, pose, girl, col, h):
    def b_(): gingerman(T(0, 0, .0022), h, pose, girl, col); [(pipe(B("tin"), [(fx * h, -.0068, fz * h + .0016), (fx * h, -.0056, fz * h + .0003), (fx * h, 0, fz * h + .0003), (fx * h, .0060, fz * h + .0003)], .0006, 6, noise=0), [pipe(B("tin"), [(fx * h, y_, fz * h + .0003), (fx * h, y_, fz * h + .0034)], .0006, 5, noise=0) for y_ in (-.0028, .0028)]) for fx, fz in (((-.12, .0), (.26, .115)) if pose == 2 else ((-.17, .0), (.17, .0)))]
    return obj(f"skater {k}", b_, T(px, py, ICEZ))
def path(e, r0, r1, t0, w, dirn, yaw0):
    def P(t): a = t0 + dirn * (w * t + .22 * math.sin(.9 * t + t0)); q = 1 + .10 * math.sin(.53 * t + t0 * 2); return np.array([px + r0 * q * math.cos(a), py + r1 * q * math.sin(a)])
    tt = np.r_[np.arange(0, 6, .25), np.arange(6, 13, .05), np.arange(13, 56.1, .25)]
    for t in tt:
        p = P(t); v = (P(t + .02) - P(t - .02)) / .04; c = (P(t + .04) - 2 * p + P(t - .04)) / .0016; hd = math.atan2(v[1], v[0]); yaw = yaw0 + .75 * math.sin(hd * 1.0 + .5) + .30 * rn(t, .35, 14 + int(t0 * 3)); acc = Rz(-yaw)[:2, :2] @ c; e.location = (*p, ICEZ + .0002); e.rotation_euler = (float(np.clip(-acc[1] * 4.0, -.22, .22)) + .05 * math.sin(2.3 * t + t0), float(np.clip(acc[0] * 6.5, -.26, .26)) + .06 * math.sin(2.1 * t + t0 * 1.7), yaw)
        e.keyframe_insert("location", frame=t * FPS); e.keyframe_insert("rotation_euler", frame=t * FPS)
path(skater(1, 1, False, (.52, .02, .02), .040), .118, .052, 2.6, .52, 1, -.25); path(skater(2, 2, True, (.10, .22, .50), .037), .070, .030, -2.5, .56, 1, .35)
# garlands of fruit leather flags: a travelling wave from two shape keys
def garland(name, A, C, n, sag):
    A, C = np.asarray(A, float), np.asarray(C, float); t = np.linspace(0, 1, n * 6 + 1); P = A + (C - A) * t[:, None]; P[:, 2] -= sag * 4 * t * (1 - t); d = (C - A) / np.linalg.norm(C - A); wd = np.cross(d, (0, 0, 1)); keep = dict(Bag.all); Bag.all.clear(); pipe(B("matt"), P, .0006, 5, c=(.55, .5, .4)); 
    for i in range(n):
        q = P[i * 6 + 1:i * 6 + 6]; c = (RED, (.80, .74, .64), (.06, .22, .10), (.62, .34, .04))[i % 4]; V = []; m = 7
        for k, p in enumerate(q):
            f = 1 - abs(k - 2) / 2.0; 
            for j in range(m): V.append(p + [0, 0, -.0010 - (.0035 + .0105 * f) * j / (m - 1)])
        V = np.array(V); ii, jj = np.meshgrid(np.arange(4), np.arange(m - 1), indexing="ij"); u = (ii * m + jj).ravel(); F = np.stack([u, u + 1, u + m + 1, u + m], 1); B("matt").add(V, F, 1, .5, c); B("matt").add(V + wd * .0007, F[:, ::-1], 1, .5, c)
    o = bag_objects(None, MAT, W, name + " ")[0]; Bag.all.update(keep); N_ = len(o.data.vertices); X = np.empty(N_ * 3); o.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3); s_ = (X - A) @ d; L_ = np.linalg.norm(C - A); line = np.interp(s_, t * L_, P[:, 2]); low = np.clip(line - X[:, 2], 0, .02); amp = (.0006 + .0026 * np.sin(np.pi * np.clip(s_ / L_, 0, 1)) + low * .42)[:, None]; ph = s_ / .055 * 2 * np.pi * .55 - low * 60
    o.shape_key_add(name="Basis"); 
    for nm, q in (("s", np.sin(ph)), ("c", np.cos(ph))):
        k = o.shape_key_add(name=nm); k.slider_min = -2; k.slider_max = 2; Y = X + wd * (amp[:, 0] * q)[:, None]; k.data.foreach_set("co", Y.astype(np.float32).ravel())
        for t_ in np.r_[np.arange(0, 6, .25), np.arange(6, 14, .08), np.arange(14, 56.1, .25)]: g = .75 + .45 * rn(t_, .5, 77); w = 5.2 * t_; k.value = g * (math.cos(w) if nm == "s" else -math.sin(w)); k.keyframe_insert("value", frame=t_ * FPS)
top = lambda k, dz: np.array([P_H[k][0], P_H[k][1], Z(*P_H[k][:2]) + dz])
c0 = (CLM @ np.array([.040, -.040, .165, 1]))[:3]; garland("garland a", c0, top(4, .118) + [-.040, -.055, 0], 11, .022); garland("garland b", (CLM @ np.array([-.040, -.040, .150, 1]))[:3], top(5, .118) + [.030, -.060, 0], 9, .016); garland("garland c", top(0, .135) + [-.070, .035, 0], top(2, .115) + [.030, -.062, .0], 9, .016)
# laundry
def cloth(i, q, col, w, h):
    p = LN[q]; d = (LN[-1] - LN[0]) / np.linalg.norm(LN[-1] - LN[0]); wd = np.cross(d, (0, 0, 1)); wd /= np.linalg.norm(wd); keep = dict(Bag.all); Bag.all.clear(); u, v = np.meshgrid(np.linspace(-w / 2, w / 2, 9), np.linspace(0, h, 11)); V = p + u.ravel()[:, None] * d + v.ravel()[:, None] * np.array([0, 0, -1.0]); a, b = np.meshgrid(np.arange(10), np.arange(8), indexing="ij"); x = (a * 9 + b).ravel(); F = np.stack([x, x + 1, x + 10, x + 9], 1); B("matt").add(V, F, 1, .5, col); B("matt").add(V + wd * .0009, F[:, ::-1], 1, .5, col); o = bag_objects(None, MAT, W, f"laundry {i} ")[0]; Bag.all.update(keep); vv = np.r_[v.ravel(), v.ravel()]; uu = np.r_[u.ravel(), u.ravel()]; X = np.concatenate([V, V + wd * .0009]); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="blow"); k.slider_min = -2; k.slider_max = 2; k.data.foreach_set("co", (X + wd * (vv ** 1.4 * 2.6 + .0016 * np.sin(uu * 700 + vv * 260) * vv / h)[:, None]).astype(np.float32).ravel())
    for t_ in ALLT: k.value = .22 + .30 * math.sin(3.3 * t_ + i) * (.6 + .6 * rn(t_, .7, 40 + i)) + .4 * rn(t_, .8, 50 + i); k.keyframe_insert("value", frame=t_ * FPS)
cloth(0, 2, (.42, .03, .05), .012, .017); cloth(1, 5, (.62, .30, .05), .010, .013); cloth(2, 8, (.10, .20, .12), .013, .015)
# ---------------------------------------------------------------- candle and flame
WICK = (CM @ np.array([-.0065, .0140, .0365, 1]))[:3]
def b_():
    with at(CM @ T(-.0065, .0140, .0)): pipe(B("candy"), np.c_[np.zeros(20), np.zeros(20), np.linspace(.002, .0320, 20)], .0046, 20, noise=.04, step=.0012, cf=cane_col(.011, (.88, .82, .72), (.55, .02, .02))); blob(B("icing"), (0, 0, .0322), (.0044, .0044, .0014), 14, .12); pipe(B("matt"), [(0, 0, .032), (.0002, 0, .0345), (.0006, 0, .0370)], .0006, 5, c=BLACK); blob(B("icing"), (0, 0, .004), (.0085, .0080, .0036), 14, .2)
obj("candle", b_)
nf = N("candle flame"); hgt = nf("Attribute", dict(attribute_name="e", attribute_type="GEOMETRY")).outputs["Fac"]; lw = nf("LayerWeight", None, Blend=.35).outputs[1]; fc = nf.ramp(hgt, [(0, (.05, .12, .8)), (.13, (.45, .13, .10)), (.28, (1.0, .30, .035)), (.65, (1.0, .40, .07)), (1, (1.0, .18, .012))]); fs = nf.math("MULTIPLY", nf.ramp(hgt, [(0, .06), (.18, .10), (.40, .95), (.75, 1.0), (1, .45)]), nf.math("SUBTRACT", 1.25, lw)); fa = nf.math("MULTIPLY", nf.math("SUBTRACT", 1.0, nf.math("MULTIPLY", lw, .75)), nf.ramp(hgt, [(0, .35), (.25, .7), (1, .9)]))
FLM = nf.out(nf("MixShader", None, Fac=fa, i1=nf("BsdfTransparent"), i2=nf("Emission", None, Color=fc, Strength=nf.math("MULTIPLY", fs, 5.5))))
g = np.linspace(0, 1, 26); Hf = .029; prof = np.c_[.0058 * np.sin(np.pi * np.clip(g, 0, 1) ** .62) ** .9 * (1 - g * .25), Hf * g]; prof[-1, 0] = 0; prof[0, 0] = .0008; keep = dict(Bag.all); Bag.all.clear(); MAT["flame"] = FLM; revolve(B("flame"), prof, 20, e=np.repeat(g, 20)); fl = bag_objects(None, MAT, W)[0]; Bag.all.update(keep); fl.location = WICK + [0, 0, -.0022]
X = np.empty(len(fl.data.vertices) * 3); fl.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3); q = X[:, 2] / Hf; fl.shape_key_add(name="Basis")
for nm, D_ in (("lean", np.c_[Hf * .95 * q ** 1.6, 0 * q, -Hf * .30 * q ** 2]), ("bend", np.c_[Hf * .20 * np.sin(q * np.pi * 1.7) * q, 0 * q, 0 * q]), ("deep", np.c_[0 * q, Hf * .5 * q ** 1.6, 0 * q])): k = fl.shape_key_add(name=nm); k.slider_min = -2; k.slider_max = 2; k.data.foreach_set("co", (X + D_).astype(np.float32).ravel())
ft = np.r_[0, 9.0, TON - .02, np.arange(TON, 14, 1 / 30), np.arange(14, 56.1, .1)]; kb = fl.data.shape_keys.key_blocks
calm = lambda t: 1 - S(TON + .35, TON + 1.5, t)
for t in ft:
    u = t - TON; grow = 0.0 if u < 0 else float(np.interp(u, [0, .05, .12, .30, .50, .72, 1.0, 1.4], [.02, .22, .45, 1.18, .86, 1.07, .98, 1.0])); gust = float(np.interp(u, [0, .10, .26, .46, .66, .88, 1.15, 1.5], [0, .3, 1.05, -.55, .38, -.20, .08, 0])) if u > 0 else 0; fl.scale = (max(grow, .001) ** .6 if u >= 0 else .001,) * 2 + (max(grow * (1 + .05 * rn(t, 4, 6)), .001),); fl.keyframe_insert("scale", frame=t * FPS)
    for nm, v in (("lean", gust + .09 * rn(t, 1.3, 1) + .03), ("bend", .8 * rn(t, 2.6, 2) * (.4 + .6 * float(calm(t)))), ("deep", .10 * rn(t, 1.1, 3) - .3 * gust)): kb[nm].value = v; kb[nm].keyframe_insert("value", frame=t * FPS)
fl.visible_shadow = False
# ---------------------------------------------------------------- the drop of icing
DR0 = (CM @ np.array([-.0115, -.0318, .0868, 1]))[:3]; land = (CM @ np.array([-.0115, -.0318, .0042, 1]))[:3]; FALL = DR0[2] - land[2]; rd = .0072; tb, tp, tl = 9.75, 10.52, 10.82
ts = np.r_[TON - .05, np.arange(TON, 11.6, 1 / 30)]; NR, NS = 44, 18
def state(t):
    """length to the lowest point, drop radius, thread radius"""
    grow = float(S(TON, tb + .1, t)); st = np.clip((t - tb) / (tp - tb), 0, 1); r = rd * (.45 + .55 * grow); L = .0045 + .0085 * grow + (FALL * .46) * st ** 2.6
    if t > tp: v0 = FALL * .46 * 2.6 / (tp - tb); u = t - tp; k = (FALL - .0045 - .0085 - FALL * .46 - v0 * (tl - tp)) / (tl - tp) ** 2; L = .013 + FALL * .46 + v0 * u + k * u * u
    return min(L, FALL), r, .0040 * (1 - st) ** 2.2 + .00045
def radius(s_, L, r, th): c = L - r; d = np.where(s_ > c, r * np.sqrt(np.clip(1 - ((s_ - c) / r) ** 2, 0, 1)), r * np.exp(-np.abs((s_ - c) / (r * 1.25)) ** 1.8)); a = .0062 * np.exp(-np.maximum(s_, 0) / .0052); return np.maximum(np.where(s_ > c, d, (d ** 3 + th ** 3 + a ** 3) ** (1 / 3)), 0)
A_, B_ = [], []
for t in ts:
    L, r, th = state(t); zp = max((L - 2.2 * r) * .42, .0015); g = np.linspace(0, 1, NR)
    if t <= tp: sa = np.linspace(-.0065, zp + .0004, NR); ra = radius(sa, L, r, th) * np.sqrt(np.clip((sa + .0065) / .0055, 0, 1)); sb = zp + (L - zp) * np.sin(g * np.pi / 2); rb = radius(sb, L, r, th)
    else:
        Lp, rp, thp = state(tp); z1 = (Lp - 2.2 * rp) * .42; e = 1 - math.exp(-(t - tp) / .07); le = z1 * (1 - e) + .0075 * e; sa = np.linspace(-.0065, le, NR); ra = radius(sa, 9, rd, .0005 + .0006 * e) * np.sqrt(np.clip((sa + .0065) / .0055, 0, 1)) * np.sqrt(np.clip((le - sa) / .0012, 0, 1)); ra = np.maximum(ra, 0) + .0016 * np.exp(-((sa - le + .0018) / .0016) ** 2) * e * np.sqrt(np.clip((le - sa) / .0009, 0, 1))
        tail = (Lp - z1 - 2 * rp) * math.exp(-(t - tp) / .10) + r * .5; s0_ = L - 2 * r - tail; sb = s0_ + (L - s0_) * np.sin(g * np.pi / 2); rb = radius(sb, L, r, .0006) - .0062 * np.exp(-np.maximum(sb, 0) / .0052) * 0; rb = np.where(sb < L - r, np.minimum(rb, r), rb) * np.sqrt(np.clip((sb - s0_) / .002, 0, 1))
        if t > tl: q = 1 - math.exp(-(t - tl) / .09); wob = .16 * math.exp(-(t - tl) / .12) * math.sin((t - tl) * 26); Rf = r * (1.0 + .95 * q); Hf_ = 2 * r * (1 - q) + r * .62 * q; Hf_ *= 1 + wob; al_ = g * np.pi / 2; rb = Rf * np.sin(np.pi * (.02 + .98 * g) ** .8 * .5 + 0) if False else Rf * (np.sin(g * np.pi) ** .55 if False else np.sqrt(np.clip(1 - (1 - np.minimum(g * 1.25, 1)) ** 2, 0, 1))); sb = FALL - Hf_ * (1 - g ** 2.2) + .0010 * q; rb = np.where(g > .93, rb * np.sqrt(np.clip((1 - g) / .07, 0, 1)), rb)
    A_.append((sa, np.maximum(ra, 1e-5))); B_.append((sb, np.maximum(rb, 1e-5)))
def anim(name, SQ_):
    a = np.linspace(0, 2 * np.pi, NS, endpoint=False); mk = lambda s_, r_: np.stack([np.outer(r_, np.cos(a)), np.outer(r_, np.sin(a)), np.repeat(-s_[:, None], NS, 1)], -1).reshape(-1, 3); keep = dict(Bag.all); Bag.all.clear(); i, j = np.meshgrid(np.arange(NR - 1), np.arange(NS), indexing="ij"); x = i * NS + j; y = i * NS + (j + 1) % NS; B("icing").add(mk(*SQ_[0]), np.stack([x, x + NS, y + NS, y], -1).reshape(-1, 4), closed=True); o = bag_objects(None, MAT, W, name + " ")[0]; Bag.all.update(keep); o.location = DR0; o.shape_key_add(name="Basis")
    for n_, (t, q) in enumerate(zip(ts[1:], SQ_[1:]), 1):
        k = o.shape_key_add(name=f"{n_:03d}"); k.data.foreach_set("co", mk(*q).astype(np.float32).ravel()); k.value = 0; k.keyframe_insert("value", frame=ts[n_ - 1] * FPS); k.value = 1; k.keyframe_insert("value", frame=t * FPS)
        if n_ < len(ts) - 1: k.value = 0; k.keyframe_insert("value", frame=ts[n_ + 1] * FPS)
anim("hanging icing", A_); anim("falling drop", B_)
for nm in ("hanging icing icing", "falling drop icing", "clock pivot", "hour hand"):   # a hair of movement, so that nothing that moved ever stands quite still (Cycles keeps old copies otherwise)
    o = bpy.data.objects[nm]; p = o.location.copy(); [(setattr(o, "location", p + Vector((0, 0, 1e-5 * math.sin(i * 1.7)))), o.keyframe_insert("location", frame=i * 6)) for i in range(0, 561)]
say("drop", FALL)
# ---------------------------------------------------------------- sugar in the air
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); SC = bpy.context.scene
def specks(name, C, DR, size, life, ph, sway, fade, n_side=5):
    """many tiny lumps in one mesh; geometry nodes carry each along its own way for ever"""
    n = len(C); oc = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); of = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]); r = np.random.default_rng(len(C)); V = oc[None] * (size[:, None] * r.uniform(.55, 1.25, (n, 6)))[..., None]; q = r.normal(size=(n, 4)); q /= np.linalg.norm(q, axis=1)[:, None]; w, x, y, z = q.T; Ro = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(n, 3, 3); V = np.einsum("nij,nkj->nki", Ro, V).reshape(-1, 3); F = (of[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3); o = quads(name, V, F, W, MAT["flake"]); m = o.data
    for nm, v in (("c0", C), ("dr", DR), ("sw", sway)): m.attributes.new(nm, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.repeat(v, 6, 0).astype(np.float32).ravel())
    for nm, v in (("ph", ph), ("iv", 1 / life), ("fa", fade)): m.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", np.repeat(v, 6).astype(np.float32))
    g = bpy.data.node_groups.get("sugar drift") or drift_nodes(); md = o.modifiers.new("drift", "NODES"); md.node_group = g; return o
def drift_nodes():
    g = bpy.data.node_groups.new("sugar drift", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); nn = g.nodes; lk = g.links.new; gi, go = nn.new("NodeGroupInput"), nn.new("NodeGroupOutput"); sec = nn.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    def at_(nm, ty): q = nn.new("GeometryNodeInputNamedAttribute"); q.data_type = ty; q.inputs["Name"].default_value = nm; return q.outputs["Attribute"]
    def ma(op, *a):
        q = nn.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate(a): lk(v, q.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(q.inputs[i], "default_value", v)
        return q.outputs[0]
    def vm(op, *a):
        q = nn.new("ShaderNodeVectorMath"); q.operation = op
        for i, v in enumerate(a):
            s_ = q.inputs[i] if op != "SCALE" or i == 0 else q.inputs["Scale"]; lk(v, s_) if isinstance(v, bpy.types.NodeSocket) else setattr(s_, "default_value", v)
        return q.outputs[0]
    def ssm(a, b, x): q = nn.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"; lk(x, q.inputs[0]); q.inputs[1].default_value = a; q.inputs[2].default_value = b; return q.outputs[0]
    ph = at_("ph", "FLOAT"); u = ma("FRACT", ma("ADD", ph, ma("MULTIPLY", sec, at_("iv", "FLOAT")))); c = vm("ADD", at_("c0", "FLOAT_VECTOR"), vm("SCALE", at_("dr", "FLOAT_VECTOR"), u)); p6 = ma("MULTIPLY", ph, 97.0)
    cx = nn.new("ShaderNodeCombineXYZ"); lk(ma("SINE", ma("ADD", ma("MULTIPLY", sec, 1.3), p6)), cx.inputs[0]); lk(ma("SINE", ma("ADD", ma("MULTIPLY", sec, .97), ma("MULTIPLY", p6, 1.7))), cx.inputs[1]); lk(ma("SINE", ma("ADD", ma("MULTIPLY", sec, 1.9), ma("MULTIPLY", p6, 2.3))), cx.inputs[2]); c = vm("ADD", c, vm("SCALE", vm("MULTIPLY", cx.outputs[0], at_("sw", "FLOAT_VECTOR")), ssm(0, .12, u)))
    f = ma("MULTIPLY", ssm(0.0, .05, u), ssm(1.0, .985, u)); f2 = ma("MULTIPLY", ssm(0.0, .08, u), ssm(1.0, .35, u)); fa = at_("fa", "FLOAT"); f = ma("ADD", ma("MULTIPLY", f, ma("SUBTRACT", 1.0, fa)), ma("MULTIPLY", f2, fa)); vr = nn.new("ShaderNodeVectorRotate"); vr.rotation_type = "AXIS_ANGLE"; lk(nn.new("GeometryNodeInputPosition").outputs[0], vr.inputs["Vector"]); vr.inputs["Axis"].default_value = (.4, .7, .59); lk(ma("ADD", ma("MULTIPLY", sec, ma("ADD", .8, ma("FRACT", p6))), p6), vr.inputs["Angle"])
    sp_ = nn.new("GeometryNodeSetPosition"); lk(gi.outputs[0], sp_.inputs["Geometry"]); lk(vm("ADD", c, vm("SCALE", vr.outputs[0], f)), sp_.inputs["Position"]); lk(sp_.outputs[0], go.inputs[0]); return g
r = np.random.default_rng(77); n = 2400; a = r.uniform(0, 6.283, n); q = .74 * np.sqrt(r.random(n)); x, y = q * np.cos(a), q * np.sin(a); y = np.where(r.random(n) < .35, -np.abs(y), y); ztop = np.sqrt(np.maximum(.772 ** 2 - x * x - y * y, 0)) - .003; dx, dy = r.normal(.035, .025, n), r.normal(0, .02, n); C = np.c_[x, y, ztop]; DR = np.zeros((n, 3)); ok = np.zeros(n, bool)
for i in range(n):
    d = Vector((dx[i], dy[i], -(ztop[i] + .30))).normalized(); hit, loc, *_ = SC.ray_cast(dg, Vector(C[i]), d, distance=1.6)
    if hit and Vector(loc).length < .78: DR[i] = np.array(loc) - C[i]; ok[i] = True
C, DR = C[ok], DR[ok]; n = len(C); sz_ = np.exp(r.normal(-7.12, .34, n)); sz_ = np.minimum(sz_, .0021); specks("falling sugar", C, DR, sz_, np.linalg.norm(DR, axis=1) / (r.uniform(.045, .085, n) * (sz_ / .001) ** .3), r.random(n), np.c_[r.uniform(.002, .009, n), r.uniform(.002, .009, n), 0 * sz_], np.zeros(n)); say("flakes", n)
def puff(p, wid, dr_, n, life, size=.00085, yaw=0.):
    e = np.array([math.cos(yaw), math.sin(yaw), 0]); C = np.asarray(p) + (r.uniform(-wid, wid, n))[:, None] * e + r.normal(0, .0025, (n, 3)); D_ = np.asarray(dr_) * r.uniform(.45, 1.25, n)[:, None] + r.normal(0, .013, (n, 3)) * [1, 1, .8]; specks(f"sugar dust {len(bpy.data.objects)}", C, D_, np.exp(r.normal(math.log(size), .35, n)), life * r.uniform(.7, 1.4, n), r.random(n), np.c_[r.uniform(.003, .012, n), r.uniform(.003, .012, n), r.uniform(.002, .009, n)], np.ones(n))
zb0 = Z(bx, by); puff((bx + .03, by - .03, zb0 + bh + bw / 2 * math.tan(.80) + .024), .070, (.19, -.05, .050), 6500, 2.6, .00042, yaw=ba + math.pi / 2); puff((P_H[5][0], P_H[5][1], Z(*P_H[5][:2]) + .160), .055, (.15, -.04, .035), 4500, 2.4, .00042, yaw=P_H[5][2] + math.pi / 2)
cm = (BM @ np.array([.045, .02, bh + .092, 1]))[:3]; puff(cm, .005, (.075, .02, .15), 6000, 3.4, .00048)
# ---------------------------------------------------------------- lamps
def area(name, M, sx_, sy_, watt, col, delay, soft=.30, always=False):
    d = bpy.data.lights.new(name, "AREA"); d.shape = "RECTANGLE"; d.size = sx_; d.size_y = sy_; d.color = col; d.energy = watt; o = bpy.data.objects.new(name, d); W.objects.link(o); M = np.asarray(M).copy(); M[:3, :3] = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0); M[:3, 2] *= -1; M[:3, 0] *= -1; o.matrix_world = Matrix(M.tolist()); o.visible_camera = False; o.visible_glossy = False; d.spread = math.radians(140)
    if not always: glow(d, watt, delay, soft)
    return o
def glow(d, watt, delay, soft=.30):
    t0 = TON + delay
    for t in np.r_[0, t0 - .001, np.arange(t0, t0 + 6, .05), np.arange(t0 + 6, 56.2, .16)]: d.energy = 0. if t < t0 else watt * float(S(0, soft, t - t0)) * (1 + .10 * rn(t, 2.4, 91) + .05 * rn(t, 6, 92)); d.keyframe_insert("energy", frame=t * FPS)
RD = COL["ginger"]; RD = (1.0, .030, .016); FT = CM @ frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))
area("KEYLIGHT front", FT @ T(0, .150, .050), .075, .10, 11.0, RD, .14); fk = CM @ T(0, .058 + .136, 0)
area("KEYLIGHT flank", fk @ frame((.086, 0, .068), (0, 1, 0), (0, 0, 1), (1, 0, 0)) @ T(0, 0, .030), .25, .08, 10.0, RD, .40, .9); area("KEYLIGHT flank left", fk @ frame((-.086, 0, .068), (0, -1, 0), (0, 0, 1), (-1, 0, 0)) @ T(0, 0, .014), .25, .08, 6.0, RD, .55, .9)
c_ = lamp("KEYLIGHT candle", W, tuple(WICK + [0, 0, .010]), 1.0, (1.0, .10, .028), .006); glow(c_.data, 1.0, .0, .22); area('KEYLIGHT door', FT @ T(0, .036, .010), .034, .056, 2.2, (1.0, .045, .018), .02, .3); c_ = lamp("KEYLIGHT belfry", W, tuple((CM @ np.array([0, .044, .250, 1]))[:3]), .55, RD, .010); glow(c_.data, .55, .30, .5)
area("shop light", BM @ frame((-.030, -bl / 2 - .006, .060), (1, 0, 0), (0, .5, .87), (0, -.87, .5)) @ T(0, 0, .002), .070, .014, .95, (1.0, .34, .060), .40, .45)
L_ = Vector((-.46, .40, .44)); o = area("kitchen window", np.eye(4), .28, .34, 9, (.42, .62, 1.0), 0, always=True); o.location = L_; o.rotation_euler = (L_ - Vector((0, .0, -.1))).to_track_quat("Z", "Y").to_euler()
dm = ball("night sky", .7838, W, dome_material("dark kitchen", mats.night), 128, 96); import bmesh; bm = bmesh.new(); bm.from_mesh(dm.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < -.42 or (f.calc_center_median().y < 0 and f.calc_center_median().z < -.36)], context="FACES"); bm.to_mesh(dm.data); bm.free(); dm.visible_shadow = False; dm.visible_diffuse = False
