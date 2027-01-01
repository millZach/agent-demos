"""rd30_mat.py: fabrics, skin, rubber and mud (procedural; rest coordinates come as attributes of the points)"""
import bpy
class NT:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.b = s.nt.nodes["Principled BSDF"]; s.L = s.nt.links.new
    def n(s, t, **k):
        q = s.nt.nodes.new(t); [setattr(q, a, v) for a, v in k.items()]; return q
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L(v, sock)
        elif v is not None: sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and len(getattr(sock, "default_value", (0,) * 3)) == 4 else v
    def f(s, op, a, b=None, c=None, clamp=False):
        q = s.n("ShaderNodeMath", operation=op, use_clamp=clamp); s.put(q.inputs[0], a); s.put(q.inputs[1], b); s.put(q.inputs[2], c); return q.outputs[0]
    def add(s, *a):
        r = a[0]
        for x in a[1:]: r = s.f("ADD", r, x)
        return r
    def mul(s, *a):
        r = a[0]
        for x in a[1:]: r = s.f("MULTIPLY", r, x)
        return r
    def sub(s, a, b): return s.f("SUBTRACT", a, b)
    def abs(s, a): return s.f("ABSOLUTE", a)
    def mn(s, *a):
        r = a[0]
        for x in a[1:]: r = s.f("MINIMUM", r, x)
        return r
    def step(s, x, a, b, u=0.0, v=1.0):
        q = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); s.put(q.inputs[0], x)
        for i, z in zip((1, 2, 3, 4), (a, b, u, v)): s.put(q.inputs[i], z)
        return q.outputs[0]
    def at(s, name, vec=False): q = s.n("ShaderNodeAttribute", attribute_name=name); return q.outputs["Vector"] if vec else q.outputs["Fac"]
    def sep(s, v): q = s.n("ShaderNodeSeparateXYZ"); s.L(v, q.inputs[0]); return q.outputs
    def vm(s, op, a, b=None, sc=None):
        q = s.n("ShaderNodeVectorMath", operation=op); s.put(q.inputs[0], a)
        if b is not None: s.put(q.inputs[1], b)
        if sc is not None: s.put(q.inputs["Scale"], sc)
        return q.outputs[0]
    def noise(s, v, sc, det=3.0, ro=.5, dist=0.0, off=None):
        q = s.n("ShaderNodeTexNoise"); s.L(s.vm("ADD", v, off) if off else v, q.inputs["Vector"]); q.inputs["Scale"].default_value = sc; q.inputs["Detail"].default_value = det; q.inputs["Roughness"].default_value = ro; q.inputs["Distortion"].default_value = dist; return q.outputs[0]
    def mix(s, t, a, b): q = s.n("ShaderNodeMix", data_type="RGBA"); s.put(q.inputs[0], t); s.put(q.inputs[6], a); s.put(q.inputs[7], b); return q.outputs[2]
    def mf(s, t, a, b): q = s.n("ShaderNodeMix", data_type="FLOAT"); s.put(q.inputs[0], t); s.put(q.inputs[2], a); s.put(q.inputs[3], b); return q.outputs[0]
    def scale(s, c, k): q = s.n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); q.inputs[0].default_value = 1.0; s.put(q.inputs[6], c); r = s.n("ShaderNodeCombineColor"); [s.put(r.inputs[i], k) for i in range(3)]; s.L(r.outputs[0], q.inputs[7]); return q.outputs[2]
    def bands(s, x, lo, hi, cols):
        """cols: (upper end, colour) from low to high, sharp edges"""
        t = s.f("DIVIDE", s.sub(x, lo), hi - lo); q = s.n("ShaderNodeValToRGB"); r = q.color_ramp; r.interpolation = "CONSTANT"; p = 0.0
        for i, (e, c) in enumerate(cols): el = r.elements[i] if i < 2 else r.elements.new(min(p, 1)); el.position = min(p, 1.0); el.color = (*c, 1); p = (e - lo) / (hi - lo)
        s.L(t, q.inputs[0]); return q.outputs[0]
    def specks(s, v, sc, amount, seed=0.0, soft=.16):
        """splashes: a random size in every cell, none where amount is 0"""
        w = s.vm("ADD", v, (seed, seed * 1.7, seed * .6)); w = s.vm("ADD", w, s.vm("SCALE", s.n_col(w, sc * .8), None, .45 / sc)); q = s.n("ShaderNodeTexVoronoi"); s.L(w, q.inputs["Vector"]); q.inputs["Scale"].default_value = sc; c = s.n("ShaderNodeSeparateColor"); s.L(q.outputs["Color"], c.inputs[0]); r = s.mul(s.f("POWER", c.outputs[0], 2.6), .62, amount); return s.step(s.sub(r, q.outputs["Distance"]), -soft * .15, soft)
    def n_col(s, v, sc): q = s.n("ShaderNodeTexNoise"); s.L(v, q.inputs["Vector"]); q.inputs["Scale"].default_value = sc; q.inputs["Detail"].default_value = 2; return s.vm("SUBTRACT", q.outputs[1], (.5, .5, .5))
    def bump(s, h): q = s.n("ShaderNodeBump"); q.inputs["Distance"].default_value = 1.0; q.inputs["Strength"].default_value = 1.0; s.L(h, q.inputs["Height"]); s.L(q.outputs[0], s.b.inputs["Normal"]); return q.outputs[0]
    def set(s, **k):
        for a, v in k.items(): s.put(s.b.inputs[a.replace("_", " ")], v)
    def mud(s, r, col, rough, h, amt, big=70, mid=170, fine=430, wash=1.0):
        """mud on top of colour, roughness and height"""
        amt = s.mul(amt, s.step(s.noise(r, 13, 3, .6, off=(9, 2, 5)), .32, .64, .40, 1.35)); a = s.specks(r, big, s.mul(amt, .72), 1.3); run = s.specks(s.vm("MULTIPLY", r, (1.0, 1.0, .20)), big * 1.5, s.mul(amt, .62), 17.3); dust = s.specks(r, fine * 2.1, s.mul(amt, 1.1), 23.1); b = s.specks(r, mid, s.mul(amt, 1.15), 5.1); c = s.specks(r, fine, s.mul(amt, 1.2), 9.7); film = s.mul(s.step(s.noise(r, 14, 6, .66, off=(3, 1, 7)), .38, .66), s.step(amt, .30, 1.0), wash); m = s.f("MAXIMUM", s.f("MAXIMUM", a, b), s.f("MAXIMUM", s.f("MAXIMUM", s.mul(c, .9), s.mul(dust, .75)), s.f("MAXIMUM", s.mul(run, .8), s.mul(film, .80)))); tone = s.mix(s.noise(r, 60, 3), (.070, .043, .025), (.150, .098, .062)); return s.mix(m, col, tone), s.mf(m, rough, s.mf(s.step(s.noise(r, 9, 3, off=(4, 4, 1)), .42, .62), .34, .66)), s.add(h, s.mul(a, .0007), s.mul(b, .0005), s.mul(c, .00025), s.mul(run, .0003), s.mul(film, .0004)), m
def creases(s, r, k=1.0):
    """folds of thin cloth where it is pressed together: four directions, strength from the pose (cr) and from the pattern (cs); no fixed spacing"""
    cu, cv = s.at("cu"), s.at("cv"); q1 = s.n("ShaderNodeAttribute", attribute_name="cr"); q2 = s.n("ShaderNodeAttribute", attribute_name="cs"); S1, S2 = s.sep(q1.outputs["Color"]), s.sep(q2.outputs["Color"]); st = [s.add(S1[i], S2[i]) for i in range(3)] + [s.add(q1.outputs["Alpha"], q2.outputs["Alpha"])]; hs = []
    def fold(p, q, lp, lq, seed, sharp):
        c = s.n("ShaderNodeCombineXYZ"); s.put(c.inputs[0], s.mul(p, 1 / lp)); s.put(c.inputs[1], s.mul(q, 1 / lq)); c.inputs[2].default_value = seed; n = s.noise(c.outputs[0], 1.0, 1.2, .4, .5); return s.f("POWER", s.sub(1.0, s.mn(s.mul(s.abs(s.sub(n, .5)), 5.0), 1.0)), sharp)
    for i, (p, q) in enumerate(((cu, cv), (cv, cu), (s.mul(s.add(cu, cv), .7071), s.mul(s.sub(cu, cv), .7071)), (s.mul(s.sub(cu, cv), .7071), s.mul(s.add(cu, cv), .7071)))):
        am = s.step(s.noise(r, 9, 2, .5, off=(3.0 * i, 5.0 * i, 1.0 + i)), .46, .62); a2 = s.step(s.noise(r, 14, 2, .5, off=(5.0 * i, 1.0 + i, 3.0 * i)), .50, .66)
        hs.append(s.mul(s.add(s.mul(fold(p, q, .060, .190, 3.1 * i, 1.8), am, .0027 * k), s.mul(fold(p, q, .030, .085, 7.7 + i, 1.5), a2, .0012 * k)), s.mn(st[i], 1.0)))
    return s.add(*hs)
def nylon(name, w, P):
    """thin rain jacket. P: heights of the coloured bands of the trunk, lengths on the sleeve"""
    s = NT(name); r = s.at("rst", True); x, y, z = s.sep(r); arm, g, mud, edge, un = s.at("arm"), s.at("gseam"), s.at("mud"), s.at("edge"), s.at("under"); on = s.step(g, -.0002, .0002)
    if w:
        LB, RD, YE, TU, PU = (.17, .33, .45), (.36, .045, .045), (.49, .34, .038), (.03, .27, .26), (.115, .050, .185)
        a, b, c, d = P["z"]; e, f_ = P["s"]; body = s.bands(z, .70, 1.70, ((a, PU), (b, TU), (c, YE), (d, RD), (1.7, LB))); sl = s.bands(arm, 0.0, .8, ((e, RD), (f_, YE), (.8, TU))); col = s.mix(on, body, sl); dt = s.mn(*[s.abs(s.sub(z, q)) for q in (a, b, c, d)]); ds = s.mn(*[s.abs(s.sub(arm, q)) for q in (e, f_)]); dm = s.mf(on, dt, ds)
    else: col = s.mix(s.step(s.noise(r, 5, 3), .3, .7), (.430, .325, .050), (.505, .385, .064)); side = s.at("side"); dm = s.abs(side)
    dm = s.mn(dm, s.abs(g), s.abs(un)) if w else s.mn(dm, s.abs(g)); placket = s.step(s.f("ADD", s.abs(x), s.mul(s.step(y, .02, .05), -1.0)), -.9885, -.9905)          # flap over the zip in front
    zipl = s.mul(s.step(s.abs(x), .0022, .0012), s.step(y, .0, .02), s.sub(1.0, on)); flap = s.mul(s.step(s.abs(x), .0125, .0112), s.step(y, .0, .02), s.sub(1.0, on))
    col = s.scale(col, s.mf(s.noise(r, 7, 5, .6), .80, 1.10)); grime = s.mul(s.step(s.noise(r, 11, 6, .68, off=(7, 2, 2)), .45, .75), .34); col = s.mix(grime, col, (.10, .070, .045))
    rip = s.f("MAXIMUM", s.step(s.f("SINE", s.mul(s.add(x, s.mul(y, .8)), 1257.0)), .93, .99), s.step(s.f("SINE", s.mul(z, 1257.0)), .93, .99)); col = s.scale(col, s.mf(rip, 1.0, .90))      # ripstop squares of 5 mm
    wet = s.step(s.add(s.noise(r, 6, 5, .6, 1.2, off=(1, 5, 3)), s.mul(s.at("wet"), .36)), .56, .66); col = s.scale(col, s.mf(wet, 1.0, .72)); rough = s.mf(wet, s.mf(s.noise(r, 9, 4), .38, .47), .28)
    tape = s.mul(s.step(dm, .0052, .0040), .00030); groove = s.mul(s.step(dm, .0011, .0002), -.0007); st = s.mul(s.step(s.abs(s.sub(dm, .0034)), .0006, .0002), s.step(s.f("SINE", s.mul(s.add(x, s.mul(y, .9), s.mul(z, .7)), 1900.0)), -.2, .5), .0004);
    def tent(sc, o, sharp=1.0): q = s.sub(1.0, s.mn(s.mul(s.abs(s.sub(s.noise(r, sc, 1.0, .45, .9, off=o), .5)), 5.5), 1.0)); return q if sharp == 1.0 else s.f("POWER", q, sharp)      # sharp crinkles of thin foil-like cloth, no round pimples
    cs_ = s.n("ShaderNodeAttribute", attribute_name="cs"); c1, c2, c3 = s.sep(cs_.outputs["Color"]); much = s.mn(s.add(.30, s.mul(c1, .8), s.mul(c2, .9), s.mul(c3, .9)), 1.25); pa, pb = s.step(s.noise(r, 11, 2, .5, off=(2, 7, 1)), .44, .60), s.step(s.noise(r, 16, 2, .5, off=(8, 1, 4)), .46, .62)
    h = s.add(s.mul(tent(42, (2, 8, 1)), much, pa, .00120), s.mul(tent(95, (5, 3, 8)), much, pb, .00050), s.mul(tent(210, (1, 6, 2)), much, .00014), tape, groove, st, s.mul(s.f("SINE", s.mul(s.add(x, s.mul(y, .6)), 1570.0)), s.f("SINE", s.mul(z, 1570.0)), .00003), s.mul(s.step(s.abs(s.sub(edge, .0215)), .0009, .0002), -.0006), s.mul(s.step(edge, .0215, .0205), .0009), s.mul(flap, .0011), s.mul(zipl, -.0006))
    line = s.f("MAXIMUM", s.mul(s.step(dm, .0010, .0002), .45), s.mul(zipl, .92)); col = s.mix(line, col, (.022, .020, .020)); teeth = s.mul(zipl, s.step(s.f("SINE", s.mul(z, 2100.0)), -.3, .3)); col = s.mix(s.mul(teeth, .8), col, (.16, .16, .16))
    col, rough, h, m = s.mud(r, col, rough, h, mud, 75, 190, 460, .55); s.set(Base_Color=col, Roughness=rough, Specular_IOR_Level=.40, Sheen_Weight=.05, Sheen_Roughness=.35, Coat_Weight=0.0); nb = s.bump(h)
    t = s.n("ShaderNodeBsdfTranslucent"); s.L(col, t.inputs[0]); s.L(nb, t.inputs["Normal"]); mx = s.n("ShaderNodeMixShader"); mx.inputs[0].default_value = .09; s.L(s.b.outputs[0], mx.inputs[1]); s.L(t.outputs[0], mx.inputs[2]); s.L(mx.outputs[0], s.nt.nodes["Material Output"].inputs[0]); return s.m
def cloth(name, col0, col1, rough=.62, sheen=.25, lycra=False, seams=True):
    s = NT(name); r = s.at("rst", True); x, y, z = s.sep(r); mud, edge, un = s.at("mud"), s.at("edge"), s.at("under"); col = s.mix(s.noise(r, 9, 5, .6), col0, col1); wet = s.step(s.add(s.noise(r, 8, 5, .6, 1.0, off=(1, 5, 3)), s.mul(s.at("wet"), .30)), .50, .64); col = s.scale(col, s.mf(wet, 1.0, .55)); ro = s.mf(wet, rough, rough * .80); weave = s.mul(s.f("SINE", s.mul(s.add(x, y), 5200.0 if lycra else 3300.0)), s.f("SINE", s.mul(z, 5200.0 if lycra else 3300.0)), .00004 if lycra else .00010)
    if not lycra: tw = s.f("SINE", s.mul(s.add(x, s.mul(y, .7), z), 4200.0)); col = s.scale(col, s.mf(s.noise(r, 520, 3, .7), .62, 1.40)); col = s.scale(col, s.mf(tw, .92, 1.06)); col = s.mix(s.mul(s.step(s.mn(un, edge), .012, .001), s.step(s.noise(r, 45, 4, .6), .40, .62), .40), col, (.060, .058, .056))      # woven threads, worn light at the seams
    h = s.add(weave, s.mul(s.noise(r, 38, 4, .6, .8), .0002 if lycra else .0008))
    if not lycra: h = s.add(h, creases(s, r, 1.5), s.mul(s.sub(s.noise(r, 110, 2), .5), s.step(s.mn(un, edge), .018, .0), .0040))
    if seams: h = s.add(h, s.mul(s.step(un, .0048, .0038), .0005), s.mul(s.step(un, .0010, .0002), -.0006)); col = s.mix(s.mul(s.step(un, .0010, .0002), .5), col, (.004, .004, .004))
    h = s.add(h, s.mul(s.step(edge, .0235 if lycra else .020, .0225 if lycra else .0195), .0006), s.mul(s.step(s.abs(s.sub(edge, .0175)), .0008, .0002), -.0004)); col, ro, h, m = s.mud(r, col, ro, h, mud, 70, 170, 420, 0.0); s.set(Base_Color=col, Roughness=ro, Sheen_Weight=sheen, Sheen_Roughness=.5, Specular_IOR_Level=.20); s.bump(h); return s.m
def skin(name, img):
    s = NT(name); r = s.at("rst", True); t = s.n("ShaderNodeTexImage"); t.image = bpy.data.images.load(img, check_existing=True); col = s.mix(s.mul(s.step(s.noise(r, 11, 5, .6), .45, .75), .22), t.outputs[0], (.46, .20, .15)); col = s.mix(.30, col, (.46, .30, .235)); col = s.mix(s.mul(s.at("knee"), .30), col, (.42, .155, .115)); col = s.scale(col, s.mf(s.noise(r, 24, 5, .65), .74, 1.02)); smear = s.mul(s.step(s.noise(s.vm("MULTIPLY", r, (1.0, 1.0, .28)), 38, 5, .62, 1.0, off=(3, 9, 2)), .43, .64), s.step(s.at("mud"), .20, .75), .82); col = s.mix(smear, col, (.115, .072, .045)); wet = s.step(s.noise(r, 10, 5, .6, 1.0), .42, .60); ro = s.mf(wet, .54, .33); h = s.add(s.mul(s.noise(r, 420, 2), .00020), s.mul(s.noise(r, 60, 3), .0005)); col, ro, h, m = s.mud(r, col, ro, h, s.at("mud"), 60, 150, 380, 1.0)
    s.set(Base_Color=col, Roughness=ro, Subsurface_Weight=s.mf(m, .16, 0.0), Subsurface_Scale=.006, Subsurface_Radius=(1.0, .35, .2), Specular_IOR_Level=.5); s.bump(h); return s.m
def glove(name, back, palm):
    """riding glove: knitted back of the hand, black panel over knuckles and thumb, black inner sides of the fingers, stitched seams, cuff with a hook-and-loop tab"""
    s = NT(name); r = s.at("rst", True); d, k, al, lat, tip, kx, fi, th = [s.at(q) for q in ("dors", "joint", "along", "lat", "tip", "kx", "fing", "thumb")]; x, y, z = s.sep(r); bright = back[1] > .05; blk = (.0125, .0125, .0135)
    k1, k2 = s.mul(s.add(x, y, z), 2300.0), s.mul(s.sub(s.add(x, y), z), 2300.0); knit = s.mul(s.add(s.mul(s.f("SINE", k1), s.f("SINE", k2)), 1.0), .5); body = s.scale(back, s.mf(knit, .45, 1.15)); body = s.scale(body, s.mf(s.noise(r, 34, 5, .65), .62, 1.18)); body = s.scale(body, s.mf(s.noise(r, 800, 2, .6), .72, 1.25)); grain = s.noise(r, 700, 3, .6); pal = s.scale(blk, s.mf(grain, .55, 1.6)); panel = s.scale(blk, s.mf(knit, .7, 1.7))
    wob = s.mul(s.sub(s.noise(r, 55, 2), .5), .10); onhand = s.sub(1.0, s.step(fi, .35, .55)); lim = s.mf(onhand, .60, .16); dd = s.sub(s.add(d, wob), lim); top = s.mul(s.step(dd, -.03, .03), s.sub(1.0, s.step(tip, .45, .60)), s.sub(1.0, s.step(th, .12, .22)))      # knitted cloth: back of the hand and a strip along every finger
    edge_kn = s.sub(s.abs(s.add(kx, s.mul(wob, .02), .002)), .0150); kn = s.mul(s.step(edge_kn, .0006, -.0006), s.step(d, .0, .2)); cuff = s.step(al, .0340, .0328); col = s.mix(top, pal, body); col = s.mix(kn, col, panel); col = s.mix(cuff, col, s.scale(palm, s.mf(s.noise(r, 260, 3), .6, 1.2)))
    ta, tl = s.abs(s.sub(al, .0225)), s.abs(s.sub(lat, .004)); tab = s.mul(s.step(ta, .0092, .0086), s.step(tl, .0200, .0194), s.step(d, .05, .15)); rim = s.mul(tab, s.sub(1.0, s.mul(s.step(ta, .0076, .0070), s.step(tl, .0184, .0178)))); col = s.mix(s.mul(tab, .9), col, (.050, .051, .054)); col = s.mix(s.mul(rim, .55), col, (.012, .012, .012))
    thread = s.step(s.f("SINE", s.mul(s.add(x, s.mul(y, .8), s.mul(z, .6)), 2300.0)), -.1, .4); seam = s.mul(s.step(s.abs(dd), .060, .015), s.sub(1.0, s.f("MAXIMUM", cuff, s.step(th, .12, .22)))); s2 = s.mul(s.step(s.abs(edge_kn), .0010, .0003), s.step(d, .0, .2)); stitch = s.mul(s.f("MAXIMUM", s.mul(s.step(s.abs(s.sub(dd, .11)), .035, .012), s.sub(1.0, cuff), top), s.mul(s.step(s.abs(s.add(edge_kn, .0022)), .0006, .0002), s.step(d, .0, .2))), thread)
    col = s.mix(s.mul(s.f("MAXIMUM", seam, s2), .8), col, (.004, .004, .004)); col = s.mix(s.mul(stitch, .55), col, (.12, .16, .16) if bright else (.075, .075, .075)); wet = s.step(s.add(s.noise(r, 24, 4, .6, 1.0, off=(3, 2, 8)), s.mul(tip, .16)), .47, .56); col = s.scale(col, s.mf(wet, 1.0, .46))
    pads = s.f("POWER", s.f("MAXIMUM", s.f("SINE", s.mul(s.add(lat, .002), 290.0)), 0.0), .5)
    h = s.add(s.mul(knit, .00036), s.mul(grain, s.sub(1.0, top), .00022), s.mul(cuff, .0007), s.mul(tab, .0016), s.mul(kn, s.add(.0008, s.mul(pads, .0012))), s.mul(seam, -.0008), s.mul(s2, -.0006), s.mul(stitch, .0004), s.mul(s.f("POWER", k, 2.0), s.f("SINE", s.add(s.mul(al, 1050.0), s.mul(s.noise(r, 110, 2), 11.0))), .00045), s.mul(s.noise(r, 75, 4, .6, 1.0), .0024))
    col, ro, h, m = s.mud(r, col, s.mf(wet, .94, .74), h, s.add(s.at("mud"), s.mul(tip, .55), s.mul(kn, .15)), 110, 260, 600, .7); s.set(Base_Color=col, Roughness=ro, Sheen_Weight=.14, Sheen_Roughness=.6, Specular_IOR_Level=.13); s.bump(h); return s.m
def sock(name):
    s = NT(name); r = s.at("rst", True); col = s.mix(s.noise(r, 40, 4), (.010, .010, .011), (.028, .027, .028)); h = s.add(s.mul(s.f("SINE", s.mul(s.at("ang"), 62.0)), .00045), s.mul(s.noise(r, 50, 4), .0014), s.mul(s.f("SINE", s.mul(s.sep(r)[2], 3000.0)), .00008)); col, ro, h, m = s.mud(r, col, .82, h, s.at("mud"), 70, 170, 420, 1.0); s.set(Base_Color=col, Roughness=ro, Sheen_Weight=.4, Specular_IOR_Level=.3); s.bump(h); return s.m
def shoe(name, c0, c1, rubber=False, mudk=1.0):
    s = NT(name); r = s.at("rst", True); col = s.mix(s.noise(r, 30, 5, .6), c0, c1); h = s.add(s.mul(s.noise(r, 260 if not rubber else 90, 3), .0004), s.mul(s.noise(r, 34, 3), .0014)); over = s.at("over"); h = s.add(h, s.mul(s.step(over, -.0008, .0008), .0011)); col = s.mix(s.mul(s.step(over, -.0008, .0008), .45), col, (.018, .018, .018)); stitch = s.mul(s.step(s.abs(s.sub(over, -.0032)), .0007, .0002), s.step(s.f("SINE", s.mul(s.add(*s.sep(r)), 1700.0)), -.2, .4)); col = s.mix(s.mul(stitch, .5), col, (.10, .10, .10))
    col, ro, h, m = s.mud(r, col, s.mf(s.step(s.noise(r, 18, 4), .42, .6), .62, .30), h, s.at("mud"), 55, 140, 380, mudk); s.set(Base_Color=col, Roughness=ro, Specular_IOR_Level=.45); s.bump(h); return s.m
def dirt(s, r, lz, col, rough, h, k=1.0, top=.046):
    """mud of a wet ride on a shoe: caked from below with a ragged edge, a dull veil above it, splashes that get fewer upwards"""
    n1 = s.noise(r, 21, 6, .66, .6, off=(4, 1, 6)); lim = s.mul(s.sub(n1, .40), top * 4.2 * k); d = s.sub(lim, lz); cake = s.step(d, -.0004, .0022); veil = s.mul(s.step(d, -.030, .004), s.step(s.noise(r, 60, 5, .7, off=(2, 2, 9)), .34, .62), .62); am = s.mul(s.step(lz, .13, .02, .30, .85), k); w_ = s.vm("ADD", r, s.vm("SCALE", s.n_col(r, 260), None, .004)); dots = s.f("MAXIMUM", s.specks(w_, 120, s.mul(am, .80), 5.1, .10), s.f("MAXIMUM", s.specks(w_, 260, s.mul(am, 1.0), 9.7, .12), s.specks(w_, 620, am, 21.3, .14)))
    m = s.f("MAXIMUM", cake, s.f("MAXIMUM", veil, s.mul(dots, .92))); g = s.noise(r, 150, 5, .7); tone = s.mix(s.noise(r, 45, 4), (.052, .033, .020), (.118, .080, .052)); tone = s.scale(tone, s.mf(g, .70, 1.25)); return s.mix(m, col, tone), s.mf(m, rough, s.mf(s.step(s.noise(r, 16, 4, off=(8, 4, 1)), .42, .60), .46, .82)), s.add(h, s.mul(cake, s.add(.0009, s.mul(g, .0022))), s.mul(dots, .00016), s.mul(veil, g, .0004)), m
def upper(name, fab, sue):
    """shoe: woven fabric with panels of suede on it, double seams, creases where the toes bend"""
    s = NT(name); r = s.at("rst", True); x, y, z = s.sep(r); o, lz, fl = s.at("over"), s.at("lowz"), s.at("flex"); o = s.add(o, s.mul(s.sub(s.noise(r, 40, 2), .5), .0008)); p = s.step(o, -.0003, .0003); q1, q2 = s.mul(s.add(x, y), 3900.0), s.mul(s.sub(s.add(z, y), x), 3900.0); wv = s.mul(s.add(s.mul(s.f("SINE", q1), s.f("SINE", q2)), 1.0), .5); gr = s.noise(r, 900, 3, .7); c1 = s.scale(fab, s.mf(wv, .40, 1.45)); c2 = s.scale(sue, s.mf(gr, .55, 1.40)); c2 = s.scale(c2, s.mf(s.noise(r, 26, 5, .65), .62, 1.20)); col = s.mix(p, c1, c2)
    th = s.step(s.f("SINE", s.mul(s.add(x, s.mul(y, .9), s.mul(z, .8)), 2700.0)), -.3, .3); sti = s.mul(s.step(s.abs(s.sub(o, .0023)), .00048, .0002), th); col = s.mix(s.mul(sti, .70), col, (.17, .165, .155)); col = s.mix(s.mul(s.step(s.abs(o), .0012, .0002), .7), col, (.006, .006, .006))
    c = s.n("ShaderNodeCombineXYZ"); s.put(c.inputs[0], s.mul(y, 95.0)); s.put(c.inputs[1], s.mul(x, 16.0)); s.put(c.inputs[2], s.mul(z, 14.0)); f_ = s.noise(c.outputs[0], 1.0, 2.0, .5, .5); cr = s.f("POWER", s.sub(1.0, s.mn(s.mul(s.abs(s.sub(f_, .5)), 6.0), 1.0)), 1.4); col = s.scale(col, s.sub(1.0, s.mul(cr, fl, .35)))
    h = s.add(s.mul(wv, s.sub(1.0, p), .00030), s.mul(gr, p, .00016), s.mul(s.step(o, -.0007, .0007), .0013), s.mul(sti, .0003), s.mul(cr, fl, -.0021), s.mul(s.noise(r, 36, 4, .6), .0016)); wet = s.step(s.add(s.noise(r, 12, 5, .6), s.mul(s.step(lz, .11, .03), .20)), .50, .66); col = s.scale(col, s.mf(wet, 1.0, .58)); col, ro, h, m = dirt(s, r, lz, col, s.mf(wet, .88, .60), h, 1.25, .072); s.set(Base_Color=col, Roughness=ro, Specular_IOR_Level=.28, Sheen_Weight=.18, Sheen_Roughness=.6); s.bump(h); return s.m
def rubber(name, c0, c1):
    """sole: side wall of light rubber with a line round it, dark tread"""
    s = NT(name); r = s.at("rst", True); lz = s.at("lowz"); col = s.scale(c0, s.mf(s.noise(r, 30, 5, .65), .62, 1.12)); col = s.mix(s.step(lz, .0052, .0044), col, c1); col = s.mix(s.mul(s.step(s.abs(s.sub(lz, .0172)), .0010, .0004), .8), col, (.018, .018, .019)); scuff = s.step(s.noise(s.vm("MULTIPLY", r, (1.0, .25, 1.6)), 90, 5, .7), .56, .66); col = s.mix(s.mul(scuff, .45), col, (.10, .095, .088)); h = s.add(s.mul(s.noise(r, 300, 3), .0002), s.mul(s.step(s.abs(s.sub(lz, .0172)), .0010, .0004), -.0006)); col, ro, h, m = dirt(s, r, lz, col, .55, h, 1.15, .040); s.set(Base_Color=col, Roughness=ro, Specular_IOR_Level=.38); s.bump(h); return s.m
def lace(name, c):
    """woven band, also lining and tongue"""
    s = NT(name); r = s.at("rst", True); x, y, z = s.sep(r); q1, q2 = s.mul(s.add(x, y, z), 4700.0), s.mul(s.sub(s.add(y, z), x), 4700.0); wv = s.mul(s.add(s.mul(s.f("SINE", q1), s.f("SINE", q2)), 1.0), .5); col = s.scale(c, s.mf(wv, .55, 1.25)); col = s.scale(col, s.mf(s.noise(r, 70, 5, .7), .55, 1.10)); col, ro, h, m = dirt(s, r, s.at("lowz"), col, .85, s.add(s.mul(wv, .00028), s.mul(s.noise(r, 60, 3), .0010)), .72); s.set(Base_Color=col, Roughness=ro, Sheen_Weight=.25, Specular_IOR_Level=.2); s.bump(h); return s.m
def clod(name): s = NT(name); r = s.at("rst", True); g = s.noise(r, 240, 6, .7); s.set(Base_Color=s.scale(s.mix(s.noise(r, 60, 3), (.050, .032, .020), (.110, .074, .048)), s.mf(g, .6, 1.3)), Roughness=s.mf(s.step(s.noise(r, 30, 3), .45, .55), .42, .85), Specular_IOR_Level=.4); s.bump(s.mul(g, .0030)); return s.m
def water(name): s = NT(name); s.set(Base_Color=(.97, .98, 1.0), Roughness=.02, IOR=1.33, Transmission_Weight=1.0); return s.m
def base(name):
    """dark base layer, fine rib"""
    s = NT(name); r = s.at("rst", True); x, y, z = s.sep(r); a = s.f("ARCTAN2", s.sub(y, .0), x); s.set(Base_Color=s.scale((.020, .021, .024), s.mf(s.noise(r, 60, 4), .7, 1.3)), Roughness=.85, Sheen_Weight=.3, Specular_IOR_Level=.2); s.bump(s.add(s.mul(s.f("SINE", s.mul(a, 170.0)), .00028), s.mul(s.noise(r, 45, 3), .0012))); return s.m
def plain(name, c, ro=.8): s = NT(name); s.set(Base_Color=c, Roughness=ro); return s.m
