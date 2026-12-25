"""the star itself: glass panes (each a window into the room, by ray portal), brass, frost, snow, icicles, sleeve"""
from kit import *
import random
S = .88; TH = math.radians(16.0); H = 1.66 * math.cos(TH) / S + .03; Y0 = 0.0; OFF = (0.0, 0.0, -120.0)
rng = np.random.default_rng(7); T0 = T_STAR
def rot(a, r, y=0.0): return np.array([r * math.cos(a), y, r * math.sin(a)])
O = [rot(math.pi / 2 + k * 2 * math.pi / 5, 2.05) for k in range(5)]; I = [rot(math.pi / 2 + (k + .5) * 2 * math.pi / 5, .95) for k in range(5)]
PP = [rot(math.pi / 2 + (k + .5) * 2 * math.pi / 5, .88, -.40) for k in range(5)]; MM = [rot(math.pi / 2 + k * 2 * math.pi / 5, .80, -.50) for k in range(5)]
def mirror(p): return p * np.array([1, -1, 1])
def facets():
    """list of (corner arrays, kind) of the front; the middle is a slightly domed pane"""
    F = []
    for k in range(5):
        o, m, a, b, ia, ib = O[k], MM[k], PP[k - 1], PP[k], I[k - 1], I[k]
        F += [([o, m, a], 1), ([o, b, m], 1), ([o, a, ia], 2), ([o, ib, b], 2)]
    return F
def fan():
    R_ = []
    for k in range(5): R_ += [MM[k], PP[k]]
    return R_
def value_curve(nt, name, pairs):
    v = nt.nodes.new("ShaderNodeValue"); v.name = name
    for t, x in pairs: v.outputs[0].default_value = x; v.outputs[0].keyframe_insert("default_value", frame=t * FPS)
    return v
def glow_curve(nt, name, peak, rest):
    return value_curve(nt, name, [(0, 0.0), (T0 + .02, 0.0), (T0 + .16, peak * .30), (T0 + .40, peak * .9), (T0 + .62, peak), (T0 + 2.2, rest), (T_END, rest)])
def pane_material(front=True):
    n = N("star pane" if front else "star pane back"); g = n("NewGeometry"); L = n("TexCoord").outputs["Object"]
    at = lambda nm: n("Attribute", dict(attribute_name=nm)).outputs["Fac"]
    ed, fid = at("edge"), at("fid")
    w1 = n("TexNoise", None, Vector=L, Scale=3.1, Detail=1.5).outputs[0]; w2 = n("TexNoise", None, Vector=n("Mapping", None, Vector=L, Scale=(1, 1, .35)), Scale=11, Detail=1).outputs[0]
    wav = n.math("ADD", n.math("MULTIPLY", w1, 1.0), n.math("MULTIPLY", w2, .22)); vo = n("TexVoronoi", None, Vector=L, Scale=16); bub = n.ramp(vo.outputs["Distance"], [(.035, 1.0), (.055, 0.0)])
    b = n("Bump", None, Height=n.math("ADD", wav, n.math("MULTIPLY", bub, .5)), Strength=.35, Distance=.05)
    lw = n("Fresnel", None, IOR=1.45, Normal=b.outputs[0]).outputs[0]; gl = n("BsdfGlossy", None, Roughness=.02, Normal=b.outputs[0], Color=(.95, .97, 1))
    glow = glow_curve(n.t, "GLOW", 1.0, 1.0).outputs[0]; lp = n("LightPath")
    if front:
        sub = n("VectorMath", dict(operation="SUBTRACT"), i0=b.outputs[0], i1=g.outputs["Normal"]); d0 = n("VectorMath", dict(operation="SCALE"), i0=g.outputs["Incoming"]); d0.inputs["Scale"].default_value = -1
        d1 = n("VectorMath", dict(operation="SCALE"), i0=sub.outputs[0]); d1.inputs["Scale"].default_value = -.055
        dd = n("VectorMath", dict(operation="NORMALIZE"), i0=n("VectorMath", dict(operation="ADD"), i0=d0.outputs[0], i1=d1.outputs[0]).outputs[0]).outputs[0]
        def turn(v): q = n("VectorRotate", dict(rotation_type="X_AXIS"), Vector=v); q.inputs["Angle"].default_value = -TH; return q.outputs[0]
        sc = n("VectorMath", dict(operation="SCALE"), i0=L); sc.inputs["Scale"].default_value = 1 / S
        home = n("VectorMath", dict(operation="SUBTRACT"), i0=g.outputs["Position"], i1=L).outputs[0]
        P = n("VectorMath", dict(operation="ADD"), i0=n("VectorMath", dict(operation="ADD"), i0=home, i1=turn(sc.outputs[0])).outputs[0], i1=(OFF[0], OFF[1] + Y0, OFF[2] + H)).outputs[0]
        tint = n.ramp(ed, [(0.0, (.30, .36, .33)), (.03, (.72, .78, .74)), (.12, (.93, .955, .94))])
        thru = n("BsdfRayPortal", None, Color=tint, Position=P, Direction=turn(dd))
    else: thru = n("BsdfDiffuse", None, Color=(.02, .025, .03))
    clear = n("MixShader", None, Fac=n.math("MULTIPLY", lw, .8), i1=thru, i2=gl)
    # frost: along the seams, more where a pane looks up
    nz = n("SeparateXYZ", None, Vector=g.outputs["True Normal"]).outputs[2]; f1 = n("TexNoise", None, Vector=L, Scale=8, Detail=10, Roughness=.72).outputs[0]; wob = n("VectorMath", dict(operation="SCALE"), i0=n("TexNoise", None, Vector=L, Scale=9, Detail=3).outputs["Color"]); wob.inputs["Scale"].default_value = .16; Lw = n("VectorMath", dict(operation="ADD"), i0=L, i1=wob.outputs[0]).outputs[0]
    def ferns(sc, rx, w0, w1):                                                 # long thin crystals: cells stretched along one direction
        v = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=n("Mapping", None, Vector=Lw, Rotation=(0, rx, 0), Scale=(1, 1, .22)).outputs[0], Scale=sc).outputs[0]; return n.ramp(v, [(w0, 1.0), (w1, 0.0)])
    f2 = n.math("MAXIMUM", n.math("MAXIMUM", ferns(30, .7, .015, .11), ferns(34, -.9, .015, .10)), n.math("MULTIPLY", ferns(85, 2.2, .03, .2), .7))
    reach = n.math("ADD", .026, n.math("MULTIPLY", n.math("ADD", nz, .35, True), .095)); h = n.math("ADD", n.math("DIVIDE", ed, reach), n.math("MULTIPLY", n.math("SUBTRACT", f1, .5), 2.2))
    fr = n.math("MULTIPLY", n.ramp(h, [(.35, 1.0), (1.0, 0.0)]), n.math("ADD", .30, n.math("MULTIPLY", f2, .70)), True)
    fr = n.math("MULTIPLY", fr, .85); white = n("AddShader", None, i0=n("BsdfDiffuse", None, Color=(.42, .45, .50)), i1=n("BsdfTranslucent", None, Color=(.40, .43, .47)))
    base = n("MixShader", None, Fac=fr, i1=clear, i2=white)
    # light in the glass: strongest at the seams and in the points, thin in the middle at first
    rad = n("VectorMath", dict(operation="LENGTH"), i0=n("VectorMath", dict(operation="MULTIPLY"), i0=L, i1=(1, 0, 1)).outputs[0]).outputs["Value"]
    fill = value_curve(n.t, "FILL", [(0, 0.0), (T0 + .8, 0.0), (T0 + 2.6, 1.0), (T_END, 1.0)]).outputs[0]
    edge = n.ramp(ed, [(0.0, 1.0), (.035, .42), (.12, .13), (.45, .05)]); cen = n.ramp(n.math("MULTIPLY", rad, .5), [(.24, .04), (.42, .18), (.62, .42), (.95, .95)])
    pat = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", edge, 4.2), n.math("MULTIPLY", w1, .8)), cen)
    full = n.math("ADD", n.math("ADD", 2.4, n.math("MULTIPLY", fid, 3.4)), n.math("MULTIPLY", edge, 2.2)); mix = n.math("ADD", n.math("MULTIPLY", pat, n.math("SUBTRACT", 1.0, fill)), n.math("MULTIPLY", full, fill))
    st = n.math("ADD", n.math("MULTIPLY", n.math("ADD", mix, n.math("MULTIPLY", fr, 1.7)), lp.outputs["Is Camera Ray"]), n.math("MULTIPLY", 26.0, n.math("SUBTRACT", 1.0, lp.outputs["Is Camera Ray"])))
    em = n("Emission", None, Color=n.ramp(ed, [(0, (1, .47, .15)), (.3, (1, .60, .26))]), Strength=n.math("MULTIPLY", st, glow))
    m = n.out(n("AddShader", None, i0=base, i1=em)); return m
def tri_grid(A, B, C, nn=26):
    V = []; F = []; idx = {}
    for i in range(nn + 1):
        for j in range(nn + 1 - i): idx[i, j] = len(V); a, b = i / nn, j / nn; V.append(A * a + B * b + C * (1 - a - b))
    for i in range(nn):
        for j in range(nn - i):
            F.append((idx[i, j], idx[i + 1, j], idx[i, j + 1]))
            if j < nn - i - 1: F.append((idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]))
    return np.array(V), np.array(F)
def segdist(P, a, b): d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1)
def panes(c):
    for side_, nm in ((1, "star glass front"), (-1, "star glass back")):
        VV, FF, E, ID, o = [], [], [], [], 0
        def add(V, F, e, i):
            nonlocal o
            VV.append(V); FF.append(F + o); E.append(e); ID.append(np.full(len(V), i)); o += len(V)
        for cs, kd in facets():
            cs = [np.array(x) if side_ > 0 else mirror(x) for x in cs]; V, F = tri_grid(*cs); nrm = np.cross(cs[1] - cs[0], cs[2] - cs[0])
            if nrm[1] * side_ > 0: F = F[:, ::-1]
            add(V, F, np.min([segdist(V, cs[i], cs[(i + 1) % 3]) for i in range(3)], 0), rng.random())
        rim = [x if side_ > 0 else mirror(x) for x in fan()]; cen = np.array([0, -.60 * side_, 0]); K = 16; ring = np.array([np.array(rim[i]) * (1 - j / 12) + np.array(rim[(i + 1) % 10]) * (j / 12) for i in range(10) for j in range(12)]); m = len(ring)
        q = np.linspace(0, 1, K + 1)[1:]; V = [cen[None]] + [np.stack([ring[:, 0] * a, cen[1] + (ring[:, 1] - cen[1]) * a ** 2.2, ring[:, 2] * a], 1) for a in q]; V = np.concatenate(V); F = [(0, 1 + (j + 1) % m, 1 + j) for j in range(m)]
        for i in range(K - 1):
            for j in range(m): a, b = 1 + i * m + j, 1 + i * m + (j + 1) % m; F += [(a, b, b + m), (a, b + m, a + m)]
        F = np.array(F); t = V[F[m + 5]]; nr = np.cross(t[1] - t[0], t[2] - t[0]); F = F[:, ::-1] if nr[1] * side_ > 0 else F
        add(V, F, np.min([segdist(V, rim[i], rim[(i + 1) % 10]) for i in range(10)], 0), .35)
        ob = quads(nm, np.concatenate(VV), np.concatenate(FF), c, pane_material(side_ > 0))
        for a, v in (("edge", E), ("fid", ID)): ob.data.attributes.new(a, "FLOAT", "POINT").data.foreach_set("value", np.concatenate(v).astype(np.float32))
def old_brass():
    n = N("star brass"); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=9, Detail=9, Roughness=.68).outputs[0]; f = n("TexNoise", None, Vector=ob, Scale=60, Detail=6).outputs[0]
    p = n("TexNoise", None, Vector=ob, Scale=4.2, Detail=7, Roughness=.7).outputs[0]; pat = n.ramp(p, [(.56, 0.0), (.68, 1.0)])
    col = n("Mix", dict(data_type="RGBA"), Factor=n.math("MULTIPLY", pat, .55), i6=n.ramp(a, [(.32, (.16, .085, .028)), (.55, (.52, .32, .11)), (.7, (.78, .52, .20))]), i7=(.10, .17, .13)).outputs[2]
    nz = n("SeparateXYZ", None, Vector=n("NewGeometry").outputs["Normal"]).outputs[2]; fr = n.ramp(n.math("ADD", n.math("MULTIPLY", nz, .5), n.math("MULTIPLY", f, .8)), [(.62, 0.0), (.86, .8)])
    s1 = n("BsdfPrincipled", None, Base_Color=col, Metallic=n.math("SUBTRACT", 1.0, n.math("MULTIPLY", pat, .5)), Roughness=n.math("ADD", .24, n.math("MULTIPLY", a, .30)), Normal=n("Bump", None, Height=n.math("ADD", a, n.math("MULTIPLY", f, .5)), Strength=.35, Distance=.012).outputs[0])
    return n.out(n("MixShader", None, Fac=fr, i1=s1, i2=n("BsdfPrincipled", None, Base_Color=(.62, .67, .75), Roughness=.55, Subsurface_Weight=.0)))
def snow_mat():
    n = N("star snow"); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=42, Detail=8, Roughness=.7).outputs[0]; g = n("TexVoronoi", None, Vector=ob, Scale=210).outputs; c = n("TexNoise", None, Vector=ob, Scale=11, Detail=4).outputs[0]
    b = n("Bump", None, Height=n.math("ADD", n.math("ADD", n.math("MULTIPLY", c, 2.2), a), n.math("MULTIPLY", g["Distance"], -.14)), Strength=.45, Distance=.014).outputs[0]; tw = n("VectorMath", dict(operation="NORMALIZE"), i0=n("VectorMath", dict(operation="ADD"), i0=n("NewGeometry").outputs["Normal"], i1=n("VectorMath", dict(operation="SUBTRACT"), i0=g["Color"], i1=(.5, .5, .5)).outputs[0]).outputs[0]).outputs[0]
    p = n("BsdfPrincipled", None, Base_Color=(.80, .85, .92), Roughness=.6, Subsurface_Weight=.5, Subsurface_Radius=(.03, .035, .045), Subsurface_Scale=.6, Normal=b); sp_ = n("BsdfGlossy", None, Color=(1, 1, 1), Roughness=.12, Normal=tw)
    return n.out(n("MixShader", None, Fac=n.math("MULTIPLY", n.ramp(n("SeparateColor", None, Color=g["Color"]).outputs[1], [(.80, 0.0), (.84, 1.0)]), .35), i1=p, i2=sp_))
def ice_mat():
    n = N("star ice"); ob = n("TexCoord").outputs["Object"]; b = n("Bump", None, Height=n("TexNoise", None, Vector=ob, Scale=26, Detail=3).outputs[0], Strength=.5, Distance=.01).outputs[0]
    gl = n("BsdfGlossy", None, Color=(1, 1, 1), Roughness=.05, Normal=b); tr = n("BsdfTransparent", None, Color=(.80, .87, .92)); df = n("BsdfTranslucent", None, Color=(.55, .65, .75))
    x = n("MixShader", None, Fac=n.math("ADD", .10, n("LayerWeight", None, Blend=.35, Normal=b).outputs["Facing"], True), i1=tr, i2=gl)
    return n.out(n("MixShader", None, Fac=.22, i1=x, i2=df))
def blob(P, r, sq=(1, 1, 1)):
    a = ball("t", 1, blob.c, None, 12, 8); V = np.empty(len(a.data.vertices) * 3, np.float32); a.data.vertices.foreach_get("co", V); F = np.array([p.vertices[:] for p in a.data.polygons if len(set(p.vertices)) > 2]); bpy.data.objects.remove(a); return V.reshape(-1, 3) * r * np.array(sq) + P, F
def many_blobs(name, P, r, c, mat, sq=None):
    u = np.linspace(0, 2 * np.pi, 10, endpoint=False); v = np.linspace(0.001, np.pi - .001, 7); B = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), np.ones(10))], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(6), np.arange(10), indexing="ij"); a = i * 10 + j; b = i * 10 + (j + 1) % 10
    Q = np.stack([a, a + 10, b + 10, b], -1).reshape(-1, 4); P = np.asarray(P); r = np.broadcast_to(r, len(P)); s = np.ones((len(P), 3)) if sq is None else sq
    return quads(name, (P[:, None] + B[None] * (r[:, None] * s)[:, None]).reshape(-1, 3), (Q[None] + np.arange(len(P))[:, None, None] * len(B)).reshape(-1, 4), c, mat)
def seams(c, br):
    E = []
    for k in range(5):
        E += [(O[k], I[k], .026), (O[k], I[k - 1], .026), (O[k], PP[k], .014), (O[k], PP[k - 1], .014), (O[k], MM[k], .017), (MM[k], PP[k], .020), (MM[k], PP[k - 1], .020), (PP[k], I[k], .017)]
    E += [(mirror(a), mirror(b), r) for a, b, r in E if abs(a[1]) + abs(b[1]) > 0]; beads, br_, bolts = [], [], []
    for i, (a, b, r) in enumerate(E):
        L = np.linalg.norm(b - a); m = max(8, int(L / .02)); t = np.linspace(0, 1, m); P = a + (b - a) * t[:, None] + rng.normal(0, .0011, (m, 3)); rr = r * (1 + .10 * np.interp(t, np.linspace(0, 1, 14), rng.normal(0, 1, 14)))
        tube(f"seam {i:02d}", P, rr, c, br, 10); k = int(L / .055); q = np.sort(rng.random(k) * .98 + .01); beads.append(a + (b - a) * q[:, None] + rng.normal(0, r * .35, (k, 3))); br_.append(r * rng.uniform(.45, .95, k))
        if a[1] <= 0 and b[1] <= 0 and r > .016: q = np.arange(.12, L - .1, .27) / L; w = a + (b - a) * q[:, None]; w[:, 1] -= r * .9; bolts.append(w)
    many_blobs("solder", np.concatenate(beads), np.concatenate(br_), c, br); w = np.concatenate(bolts); many_blobs("bolts", w, .0125, c, br, np.tile([1, .7, 1], (len(w), 1)))
    J = [(p, .050) for p in O] + [(p, .055) for p in I] + [(p, .040) for p in PP + MM] + [(mirror(p), .040) for p in PP + MM]; many_blobs("joints", [p for p, _ in J], np.array([r for _, r in J]), c, br)
def snow_and_ice(c):
    sm, im = snow_mat(), ice_mat(); up = []; dn = []
    for k in range(5):
        for a, b, si in ((O[k], I[k], 1), (O[k], I[k - 1], -1)):
            d = b - a; nr = np.array([d[2], 0, -d[0]]); nr /= np.linalg.norm(nr); mid = (a + b) / 2; cen = O[k] * .6; nr = nr if nr @ (mid - cen) > 0 else -nr
            (up if nr[2] > .12 else dn).append((a, b, nr))
    for i, (a, b, nr) in enumerate(up):                                  # snow lies on what looks up
        L = np.linalg.norm(b - a); m = 90; t = np.linspace(.03, .985, m); q = np.interp(t, np.linspace(0, 1, 12), rng.uniform(.35, 1, 12)); q = q * np.sin(np.clip(np.minimum(t, 1 - t) * 14, 0, 1) * np.pi / 2) ** .7; r = .012 + .050 * q * nr[2] ** .5
        P = a + (b - a) * t[:, None] + np.array([0, 0, 1.0]) * (r * .55 + .012)[:, None] + nr * .012; P[:, 1] += np.interp(t, np.linspace(0, 1, 9), rng.normal(0, .010, 9)); o = tube(f"snow {i}", P, r, c, sm, 20)
        V = np.array([v.co for v in o.data.vertices]); pc = np.repeat(P, 20, 0); d = V - pc; d[:, 1] *= 1.7; d[:, 2] *= np.where(d[:, 2] < 0, .55, .9); V = pc + d; V += d * (.16 * np.sin(V[:, 0] * 23 + V[:, 2] * 31 + i) * np.sin(V[:, 1] * 37 + V[:, 0] * 19) + .10 * np.sin(V[:, 0] * 61 - V[:, 2] * 47))[:, None]; V += (np.array([np.sin(V[:, 0] * 71 + V[:, 2] * 40), np.sin(V[:, 1] * 90 + V[:, 0] * 33), np.sin(V[:, 0] * 57 - V[:, 1] * 80)]).T) * .0035; o.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); o.data.update()
    cnt = 0
    for a, b, nr in dn:
        L = np.linalg.norm(b - a); x = .06
        while x < L - .05:
            l = float(np.clip(rng.gamma(1.6, .06), .025, .34)); p = a + (b - a) * x / L + nr * .018; m = 22; t = np.linspace(0, 1, m); P = p + np.stack([0 * t + rng.normal(0, .006) * t, rng.normal(0, .012) + 0 * t, -l * t], 1); r = (.0065 + .028 * l) * (1 - t) ** .75 * (1 + .10 * np.sin(t * l * 260 + rng.random() * 6)) + .0012
            tube(f"icicle {cnt:03d}", P, r, c, im, 10); cnt += 1; x += rng.uniform(.03, .13) + l * .15
def sleeve(c, br):
    a = np.linspace(0, 2 * np.pi, 64, endpoint=False); prof = [(.075, -.90), (.10, -.96), (.115, -1.02), (.135, -1.03), (.135, -1.07), (.118, -1.08), (.125, -1.30), (.16, -1.31), (.165, -1.36), (.15, -1.375), (.165, -1.72), (.19, -1.73), (.195, -1.79), (.175, -1.80), (.19, -2.28), (.225, -2.30), (.23, -2.36), (.20, -2.37)]
    V = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1) for r, z in prof]); i, j = np.meshgrid(np.arange(len(prof) - 1), np.arange(64), indexing="ij"); x = i * 64 + j; y = i * 64 + (j + 1) % 64; o = quads("sleeve", V, np.stack([x, x + 64, y + 64, y], -1).reshape(-1, 4), c, br, False); m = o.modifiers.new("b", "BEVEL"); m.width = .004; m.segments = 2; m.limit_method = "ANGLE"
    W = np.array([[r * math.cos(q), r * math.sin(q), z] for z, r in ((-1.05, .137), (-1.335, .165), (-1.76, .195), (-2.33, .23)) for q in np.arange(0, 2 * np.pi, np.pi / 6)]); many_blobs("sleeve bolts", W, .014, c, br)
    for s in (-1, 1):                                                    # braces from the sleeve to the lower points
        e = O[2 if s < 0 else 3] * .62 + np.array([0, 0, .0]); b = np.array([s * .13, 0, -1.33]); P = b + (e - b) * np.linspace(0, 1, 20)[:, None]; P[:, 2] -= np.sin(np.linspace(0, np.pi, 20)) * .05; tube("brace", P, .014, c, br)
    # socket for the seven bulbs
    p = np.array([0, -.20, -1.20]); tube("socket", [p + (0, .10, .0), p + (0, .02, 0), p, p + (0, -.035, 0), p + (0, -.04, 0)], [.05, .055, .085, .085, .078], c, br, 28)
    q = np.array([[.055 * math.cos(x), -.24, -1.20 + .055 * math.sin(x)] for x in np.arange(6) * np.pi / 3] + [[0, -.24, -1.20]]); many_blobs("socket holes", q, .013, c, pbr("dark hole", (.01, .008, .006), .6))
def build_shell(c):
    br = old_brass(); panes(c); seams(c, br); snow_and_ice(c); sleeve(c, br)
