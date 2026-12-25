"""people, dog, fish: soft solids with cloth colours. real metres, forward +x, left +y"""
from mats import *; from animals import Vol, fur
def spline(P, n):
    P = np.asarray(P, float); E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(len(P) - 1): a, b, c, d = E[i:i + 4]; t = np.linspace(0, 1, 24, endpoint=i == len(P) - 2)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    Q = np.vstack(out); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; return np.stack([np.interp(np.linspace(0, L[-1], n), L, Q[:, i]) for i in range(Q.shape[1])], 1)
def cloth(name="p wool"):
    n = N(name); at = n("Attribute", dict(attribute_name="paint")); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=160, Detail=5, Roughness=.7).outputs[0]; w = n("TexWave", None, Vector=ob, Scale=420, Distortion=2.0).outputs[1]
    c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=1.0, i6=at.outputs["Color"], i7=n.ramp(a, [(.3, (.55, .52, .55)), (.7, (1.1, 1.1, 1.1))])).outputs[2]; k = at.outputs["Alpha"]; return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=n.math("SUBTRACT", .85, n.math("MULTIPLY", k, .6)), Metallic=k, Sheen_Weight=.5, Sheen_Roughness=.4, Normal=n("Bump", None, Height=n.math("ADD", a, n.math("MULTIPLY", w, .3)), Strength=.4, Distance=.0008).outputs[0]))
SK = (.42, .22, .15); BOOT = (.05, .025, .018); STEEL = (.65, .68, .75)
def two(a, b, l1, l2, d):
    a, b, d = (np.asarray(q, float) for q in (a, b, d)); v = b - a; L = min(np.linalg.norm(v), (l1 + l2) * .998); v = v / np.linalg.norm(v); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(l1 * l1 - x * x, 0)); d = d - v * (d @ v); return a + v * x + h * d / np.linalg.norm(d)
def leg(v, hip, knee, ank, trouser, skate=True, big=1.0):
    v.chain([hip, knee, ank], np.array([.085, .062, .05]) * big, .03, col=trouser); an = np.asarray(ank, float); v.cap(an + [0, 0, .06], an + [0, 0, -.015], .055 * big, .05, .015, col=BOOT); v.cap(an + [-.02, 0, -.045], an + [.13, 0, -.055], .042, .036, .02, col=BOOT)
    if skate: v.cap(an + [-.09, 0, -.115], an + [.19, 0, -.115], .012, .012, 0, col=STEEL, kind=1); v.cap(an + [.19, 0, -.115], an + [.225, 0, -.085], .012, .010, .004, col=STEEL, kind=1); [v.cap(an + [x, 0, -.115], an + [x, 0, -.07], .012, .014, 0, col=STEEL, kind=1) for x in (-.04, .12)]
def person(coat=(.30, .03, .05), under=(.03, .03, .05), hat=(.05, .03, .04), scarf=(.6, .5, .4), hands=((.28, .18, .95), (.28, -.18, .95)), pitch=.12, skirt=None, kind="hat", legs=((None, None), (None, None)), head=(0, 0), s=1.0, sit=False, vx=.0125, trim=(.70, .66, .60), mit=(.45, .05, .05)):
    """body, head, arms; legs as (knee, ankle) pairs or None to leave them out"""
    v = Vol((-1.0, -.95, -.35), (1.05, .95, 2.05), vx); cp, sp = np.cos(pitch), np.sin(pitch); hipz = .92 if not sit else .50
    def T(p): x, y, z = p; z = z - .92; return np.array([x * cp + z * sp, y, hipz - x * sp + z * cp])
    v.chain([T((0, 0, .92)), T((0, 0, 1.12)), T((.01, 0, 1.34))], [.150, .135, .150], .06, sc=(1, 1, 1), col=coat); v.cap(T((0, .10, 1.36)), T((0, -.10, 1.36)), .105, None, .06, col=coat)
    if skirt:                        # long coat or skirt, open below, a little blown back
        n = 9
        for i in range(n):
            t = i / (n - 1); z = .95 - skirt * t; r = .155 + .16 * t ** 1.2 * (skirt / .55); v.ell(T((-.05 * t * t - .02, 0, .92)) + [-.09 * t * t, 0, -(.95 - z)], (r, r * .92, .060), .075, col=coat)
        z = .95 - skirt; r = .32 * (skirt / .55) ** .5; v.ell(T((-.07, 0, .92)) + [-.09, 0, -skirt - .02], (r, r * .92, .035), .02, col=trim)
    else: v.ell(T((0, 0, .90)), (.165, .175, .12), .05, col=coat); v.ell(T((0, 0, .83)), (.172, .182, .035), .015, col=trim if kind != "hat" else coat)
    hd = T((.03, 0, 1.60)) + np.array([.02, 0, 0]); v.cap(T((0, 0, 1.42)), hd, .055, .055, .02, col=SK); v.ell(hd, (.095, .080, .112), .02, col=SK); v.ell(hd + [.095, 0, -.012], (.018, .015, .020), .010, col=SK)
    v.ell(T((.0, 0, 1.475)), (.105, .105, .050), .02, col=scarf); v.ell(T((.02, 0, 1.445)), (.112, .11, .040), .02, col=scarf)
    if kind == "hat": v.ell(hd + [-.005, 0, .068], (.155, .15, .018), .01, col=hat); v.cap(hd + [-.008, 0, .08], hd + [-.012, 0, .185], .083, .078, .02, col=hat); v.ell(hd + [-.005, 0, .088], (.094, .09, .018), 0, col=scarf)
    elif kind == "fur": v.ell(hd + [-.005, 0, .068], (.128, .115, .048), .02, col=trim); v.ell(hd + [-.008, 0, .110], (.098, .092, .070), .02, col=hat)
    elif kind == "bobble": v.ell(hd + [-.008, 0, .055], (.108, .098, .085), .015, col=hat); v.ell(hd + [-.004, 0, .035], (.113, .103, .026), .01, col=trim); v.ell(hd + [-.03, 0, .165], (.042,) * 3, .01, col=trim)
    elif kind == "bonnet": v.ell(hd + [-.022, 0, .015], (.112, .108, .125), .02, col=hat); v.ell(hd + [.045, 0, .03], (.028, .125, .125), .01, col=trim); v.ell(hd + [-.115, 0, -.03], (.05, .055, .05), .02, col=(.10, .045, .02))
    elif kind == "hair": v.ell(hd + [-.028, 0, .025], (.100, .094, .108), .02, col=(.12, .05, .02)); v.chain([hd + [-.10, 0, .02], hd + [-.22, 0, -.05], hd + [-.34, .03, -.09]], [.045, .038, .012], .02, col=(.12, .05, .02))
    for sd, h in zip((1, -1), hands):
        if h is None: continue
        sh = T((np.clip(h[0], -1, 1) * .16, sd * .185, 1.38)); h = np.asarray(h, float); el = two(sh, h, .30, .29, (-.35, sd * .5, -1.0)); v.chain([sh, el, h], [.072, .058, .046], .03, col=coat); d = (h - el) / np.linalg.norm(h - el); v.cap(h - d * .015, h - d * .02, .058, None, .0, col=trim); v.cap(h + d * .02, h + d * .075, .044, .040, .01, col=mit)
    for sd, (k, a) in zip((1, -1), legs):
        if a is not None: hp = np.array([0, sd * .085, hipz - .04]); leg(v, hp, k if k is not None else two(hp, a, .44, .43, (1, sd * .15, 0)), a, under)
    if s != 1.0: pass
    return v
def loose_leg(under, sd, vx=.0125):
    v = Vol((-.45, -.3, -1.15), (.5, .3, .25), vx); leg(v, np.array([0, 0, -.03]), np.array([.17, 0, -.41]), np.array([.0, 0, -.755]), under); return v
def put(v, name, c, mat, U):
    P, Q, C = v.mesh(); o = quads(name, P * U, Q, c, mat); o.data.color_attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", C.astype(np.float32).ravel()); return o
def ribbon(name, c, L, w, col, U, seed=0, T=.62, amp=.07):
    """scarf end that flies backwards (-x): two shapes give a wave running to the tip"""
    nu, nv = 34, 7; u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]
    def sh(ca, sa): ph = u * 1.5 * 2 * np.pi - .5 * v; q = amp * u ** .8 * (np.sin(ph) * ca - np.cos(ph) * sa); z = -.16 * u ** 1.5 * L; return np.stack([-L * u * .96 + 0 * v, q + .02 * v, z + w * .5 * v * (1 - .15 * u) + .35 * amp * u * (np.cos(ph + 1) * ca + np.sin(ph + 1) * sa)], -1)
    g = G(); g.grid(sh(0, 0)); n = N(name + " m"); ob = n("TexCoord").outputs["Object"]; s = n("SeparateXYZ", None, Vector=ob); st = n.math("GREATER_THAN", n.math("FRACT", n.math("MULTIPLY", s.outputs[0], 1 / (.20 * U))), .62); cc = n("Mix", dict(data_type="RGBA"), i0=st, i6=col, i7=(.72, .66, .60)).outputs[2]; m = n.out(n("AddShader", None, i0=n("BsdfDiffuse", None, Color=cc), i1=n("BsdfTranslucent", None, Color=[.25 * q for q in col]))); o = g.obj(name, c, [m], U); o.shape_key_add(name="Basis")
    for nm, X, fn in (("cos", sh(1, 0), np.cos), ("sin", sh(0, 1), np.sin)):
        k = o.shape_key_add(name=nm); k.slider_min = -1; k.data.foreach_set("co", (X * U).astype(np.float32).ravel())
        for q in np.arange(29, 42, T / 8): k.value = float(fn(2 * np.pi * q / T + seed)); k.keyframe_insert("value", frame=q * FPS)
    return o
LOOK = [dict(coat=(.30, .02, .05), kind="fur", hat=(.30, .02, .05), skirt=.52, trim=(.74, .70, .64), scarf=(.85, .30, .04)), dict(coat=(.06, .10, .26), kind="hat", hat=(.03, .03, .05), scarf=(.70, .03, .05), under=(.06, .05, .06)), dict(coat=(.36, .19, .04), kind="bobble", hat=(.04, .16, .14), scarf=(.02, .40, .34), under=(.09, .05, .03)),
        dict(coat=(.18, .05, .30), kind="bonnet", hat=(.16, .04, .26), skirt=.55, trim=(.62, .55, .60), scarf=(.80, .50, .03)), dict(coat=(.05, .22, .12), kind="hat", hat=(.07, .05, .03), scarf=(.65, .05, .40), under=(.05, .04, .04)), dict(coat=(.46, .33, .22), kind="hair", skirt=.50, trim=(.30, .12, .06), scarf=(.10, .22, .70)),
        dict(coat=(.16, .17, .22), kind="bobble", hat=(.42, .04, .04), scarf=(.72, .05, .04), under=(.10, .09, .10)), dict(coat=(.03, .16, .22), kind="fur", hat=(.03, .16, .22), skirt=.54, trim=(.75, .72, .68), scarf=(.70, .30, .06)), dict(coat=(.34, .06, .03), kind="bobble", hat=(.60, .52, .40), scarf=(.30, .10, .75), under=(.05, .05, .08), child=.72)]
def line(c, mat, U, ICE, centre, R=6.78, d=1.10, w=-.55, a0=-60., t0=34.2):
    """nine skaters hand in hand on a circle round the carousel, seen from above with the clock"""
    piv = bpy.data.objects.new("skaters", None); c.objects.link(piv); piv.location = (*centre, ICE)
    for t in (0, 60): piv.rotation_euler = (0, 0, np.radians(a0) + w * (t - t0)); piv.keyframe_insert("rotation_euler", index=2, frame=t * FPS)
    from carousel import fc_linear; fc_linear(piv); n = len(LOOK); da = d / R
    for i, L in enumerate(LOOK):
        L = dict(L); ch = L.pop("child", 1.0); first, last = i == 0, i == n - 1; ph = i * 1.9; f = 1 / ch; hf = (.53 * f, .02, 1.02 * f) if not first else (.10, .62, 1.22); hb = (-.53 * f, .02, 1.02 * f) if not last else (-.20, .66, 1.25)
        if ch < 1: hf = (.70, .02, 1.40)
        # the hand towards the middle alternates
        hands = (hf, hb) if i % 2 == 0 else (hb, hf)
        if first and i % 2 == 0: hands = (hf, hb)
        v = person(hands=hands, pitch=.20 + .04 * np.sin(i), **L); a = i * da; root = bpy.data.objects.new(f"skater {i}", None); c.objects.link(root); root.parent = piv; root.rotation_mode = "ZXY" if False else "XYZ"; root.location = np.array([R * np.cos(a), R * np.sin(a), 0]) * U; root.scale = (ch,) * 3; hd = a - np.pi / 2; b = put(v, f"skater body {i}", c, mat, U); parts = [(b, (0, 0, 0))]
        lean = bpy.data.objects.new(f"skater lean {i}", None); c.objects.link(lean); lean.parent = root; root.rotation_euler = (0, 0, hd); b.parent = lean; legs = []
        for sd in (1, -1): o = put(loose_leg(L.get("under", (.05, .04, .05)), sd), f"skater leg {i} {sd}", c, mat, U); o.parent = lean; o.location = np.array([-.01, sd * .085, .885]) * U; legs.append((o, sd))
        sc = ribbon(f"skater scarf {i}", c, .66 + .06 * np.sin(i * 2.2), .17, L["scarf"], U, i * 1.3); sc.parent = lean; sc.location = np.array([.03 + .10, .06, 1.44]) * U
        T = 1.25 + .06 * np.sin(i * 3)
        for t in np.arange(29.5, 41, T / 12):
            q = 2 * np.pi * t / T + ph; lean.rotation_euler = (np.radians(18 + 2.0 * np.sin(q)), 0, 0); lean.keyframe_insert("rotation_euler", index=0, frame=t * FPS); lean.location = (0, 0, .015 * U * np.cos(2 * q)); lean.keyframe_insert("location", index=2, frame=t * FPS)
            for o, sd in legs: s_ = np.sin(q + (0 if sd > 0 else np.pi)); bk = np.clip(s_, 0, 1) ** 1.2; o.rotation_euler = (np.radians(sd * (13 * bk + 1.5)), np.radians(41 * bk - 3), np.radians(sd * 16 * bk)); o.keyframe_insert("rotation_euler", frame=t * FPS)
    return piv
