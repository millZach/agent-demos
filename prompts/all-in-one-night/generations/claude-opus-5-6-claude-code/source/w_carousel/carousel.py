"""the carousel, real metres, z = 0 on the ice, turning part under one empty"""
from mats import *; import animals
TAU = 2 * np.pi; NS = 20; T0 = 33.2
def wake(n, late=0.0, base=0.0):
    """socket 0..1: the light coming on, first the crown (ring 0), last the platform (ring 1)"""
    v = n("Value", dict(label="wake")); s = v.outputs[0]; key(s, "default_value", [(0, -.3), (T0 - .02, -.3), (T0 + .56, 1.35), (57, 1.35)]); at = n("Attribute", dict(attribute_name="ring")).outputs["Fac"]
    return n.math("MULTIPLY", n.math("SUBTRACT", n.math("SUBTRACT", s, at), late), 4.0, True)
def linear(o_or_tree):
    pass
def tex_panels(p):
    """20 small oil paintings: polar nights, each different"""
    W, H = 512, 256; A = np.zeros((4 * H, 5 * W, 3), np.float32); x, y = np.meshgrid(np.linspace(0, 1, W), np.linspace(0, 1, H)); y = 1 - y; X = np.stack([x * 2, y, 0 * x], -1)
    for k in range(20):
        r = np.random.default_rng(k + 5); P = X.reshape(-1, 3) + [k * 9.1, 0, 0]; nz = lambda f, o=4, q=0: vn(P * f, 1.0, k + q, o).reshape(H, W); sky = np.array([.030, .012, .10]) * (1 - y[..., None]) + np.array([.10, .02, .26]) * y[..., None] * .8; sky = sky + np.array([.30, .04, .26]) * np.exp(-((y - .42) / .16) ** 2)[..., None]
        band = np.exp(-np.abs(y - .70 - .13 * np.sin(x * 5 + k) - .05 * nz([3, .5, 1], 3)) * 9) * (.65 + .6 * nz([14, .5, 1], 3, 9)); hue = [np.array([.12, .65, .34]), np.array([.62, .10, .70]), np.array([.36, .16, .95])][k % 3]; sky = sky + np.clip(band, 0, 2)[..., None] * hue
        st = r.random((H, W)) > .9985; sky[st] += .8; mx, my = r.uniform(.15, .85), r.uniform(.60, .82); d = np.hypot((x - mx) * 2, y - my); sky += (np.clip((.075 - d) * 60, 0, 1)[..., None] * np.array([.95, .85, .70]) if k % 4 == 1 else 0); I = sky
        for j, (h, a, c) in enumerate(((.40, .20, (.12, .055, .26)), (.30, .15, (.055, .03, .15)), (.18, .06, (.30, .22, .42)))):
            rg = h + a * (nz([2.5 + j, 0, 0], 5, 20 + j)); m = np.clip((rg - y) * 90, 0, 1)[..., None]; sn = np.clip((nz([7, 9, 1], 4, 31 + j) + .1) * 4, 0, 1)[..., None] * (j < 2) * np.array([.42, .32, .58]); I = I * (1 - m) + m * (np.array(c) * (.7 + .5 * y[..., None]) + sn * .55)
        for t in range(r.integers(5, 11)):                       # firs
            tx, tb, th = r.uniform(0, 1), .10 + .1 * r.random(), r.uniform(.16, .42); u = (y - tb) / th; w = (1 - u) * th * .16 * (1 + .55 * np.abs(np.sin(u * 22))); m = (np.clip((w - np.abs(x - tx) * 1) * 300, 0, 1) * (u > 0) * (u < 1))[..., None]; I = I * (1 - m) + m * (np.array([.012, .035, .045]) + np.array([.25, .24, .36]) * (np.sin(u * 22 + 1) > .55)[..., None])
        if k % 2 == 0:                                             # a small red hut with a light window, or a deer
            hx, s_ = r.uniform(.25, .75), .10; bx = np.abs(x - hx) < s_ * .5; by = (y > .12) & (y < .22); I[bx & by] = (.34, .035, .03); rf = (np.abs(x - hx) < (s_ * .72 - (y - .21) * 1.0)) & (y > .21) & (y < .28); I[rf] = (.62, .58, .72); I[(np.abs(x - hx) < .014) & (y > .145) & (y < .19)] = (1.0, .62, .18)
        else:
            hx = r.uniform(.3, .7)
            for a, b, c_, d_ in ((-.05, .05, .20, .255), (-.045, -.036, .12, .21), (-.024, -.016, .12, .21), (.024, .032, .12, .21), (.040, .048, .12, .21), (.042, .064, .24, .33), (.05, .092, .31, .345), (.040, .046, .33, .42), (.066, .072, .33, .42), (.024, .046, .385, .40), (.066, .088, .385, .40)): I[(x > hx + a) & (x < hx + b) & (y > c_) & (y < d_)] = (.10, .045, .03) if d_ < .35 else (.70, .45, .12)
        br = 1 + .28 * nz([5, 60, 1], 3, 50); I = I * br[..., None]; e = np.minimum(np.minimum(x * 2, 2 - x * 2), np.minimum(y, 1 - y)); I = np.where((np.abs(e - .035) < .008)[..., None], np.array([.80, .52, .16]), I); I = np.where((e < .022)[..., None], np.array([.16, .02, .22]), I); A[(k // 5) * H:(k // 5 + 1) * H, (k % 5) * W:(k % 5 + 1) * W] = np.clip(I, 0, 1)
    return image(p, A)
def image(name, A):
    """numpy picture (rows from the top, linear) into a packed Blender image"""
    h, w = A.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False); s = np.where(A <= .0031308, A * 12.92, 1.055 * np.clip(A, 1e-6, 1) ** (1 / 2.4) - .055); im.colorspace_settings.name = "sRGB"; B = np.ones((h, w, 4), np.float32); B[..., :3] = s[::-1]; im.pixels.foreach_set(B.ravel()); im.update(); im.pack(); return im
def uvquad(name, Q, UV, c, mat, ring=None):
    """separate quads (n,4,3) with uv (n,4,2)"""
    n = len(Q); o = quads(name, Q.reshape(-1, 3), np.arange(n * 4).reshape(-1, 4), c, mat, False); u = o.data.uv_layers.new(name="uv"); u.data.foreach_set("uv", UV.astype(np.float32).ravel())
    if ring is not None: o.data.attributes.new("ring", "FLOAT", "POINT").data.foreach_set("value", np.repeat(ring, 4).astype(np.float32))
    return o
def materials():
    M = {}
    n = N("c planks"); ob = n("TexCoord").outputs["Object"]; sp = n("SeparateXYZ", None, Vector=ob); a = n.math("ARCTAN2", sp.outputs[1], sp.outputs[0]); bd = n.math("MULTIPLY", a, 120 / TAU); fr = n.math("FRACT", bd); idn = n("TexWhiteNoise", dict(noise_dimensions="1D"), W=n.math("FLOOR", bd)).outputs[0]
    gr = n("TexNoise", None, Vector=n("CombineXYZ", None, X=n.math("MULTIPLY", bd, 7), Y=n.math("LENGTH" if False else "MULTIPLY", n("VectorMath", dict(operation="LENGTH"), i0=ob).outputs["Value"], 45), Z=idn), Scale=1.0, Detail=5).outputs[0]; gap = n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", fr, .5)), [(.455, 1.0), (.485, 0.0)])
    c = n.ramp(n.math("ADD", n.math("MULTIPLY", gr, .7), n.math("MULTIPLY", idn, .3)), [(.25, (.10, .045, .022)), (.75, (.36, .19, .09))]); c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=1.0, i6=c, i7=gap).outputs[2]; M["planks"] = n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=n.math("ADD", .28, n.math("MULTIPLY", gr, .3)), Normal=n("Bump", None, Height=n.math("ADD", gap, n.math("MULTIPLY", gr, .3)), Strength=.4, Distance=.0008).outputs[0]))
    def lacq(name, base, metal=0., ro=.25, sc=60, chip=(.62, .64), under=(.10, .05, .03), bump=.25, coat=.4):
        n = N(name); ob = n("TexCoord").outputs["Object"]; ch = wear(n, ob, sc, *chip); g = n("TexNoise", None, Vector=ob, Scale=sc * .5, Detail=7, Roughness=.7).outputs[0]; c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=1.0, i6=base, i7=n.ramp(g, [(.3, (.45, .38, .34)), (.62, (1, 1, 1))])).outputs[2]; c = n("Mix", dict(data_type="RGBA"), i0=ch, i6=c, i7=under).outputs[2]
        return n.out(n("BsdfPrincipled", None, Base_Color=c, Metallic=n.math("MULTIPLY", n.math("SUBTRACT", 1.0, ch), metal), Roughness=n.math("ADD", ro - .1, n.math("MULTIPLY", g, .3)), Normal=n("Bump", None, Height=n.math("SUBTRACT", g, n.math("MULTIPLY", ch, .5)), Strength=bump, Distance=.0008).outputs[0], Coat_Weight=coat * (1 - metal), Coat_Roughness=.1))
    M["gold"] = lacq("c gilt", (.88, .56, .17), .85, .36, 60, (.66, .68)); t_ = M["gold"].node_tree; b_ = next(q for q in t_.nodes if q.type == "BSDF_PRINCIPLED"); vv = t_.nodes.new("ShaderNodeValue"); key(vv.outputs[0], "default_value", [(0, .0), (T0, .0), (T0 + .56, .10), (57, .10)]); t_.links.new(vv.outputs[0], b_.inputs["Emission Strength"]); b_.inputs["Emission Color"].default_value = (.80, .36, .075, 1); M["red"] = lacq("c plum lacquer", (.17, .012, .11)); M["cream"] = lacq("c cream lacquer", (.66, .56, .42)); M["violet"] = lacq("c violet lacquer", (.075, .018, .26)); M["iron"] = lacq("c iron", (.05, .05, .06), .8, .45)
    M["brass"] = lacq("c brass", (.90, .62, .22), 1.0, .16, 90, (.70, .74), (.25, .13, .04), .08); n = N("c mirror"); ob = n("TexCoord").outputs["Object"]; f = wear(n, ob, 70, .60, .70); M["mirror"] = n.out(n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA"), i0=f, i6=(.86, .86, .90), i7=(.20, .17, .16)).outputs[2], Metallic=1.0, Roughness=n.math("ADD", .02, n.math("MULTIPLY", f, .5))))
    n = N("c bulbs"); w = wake(n); hot = n("Mix", dict(data_type="RGBA"), i0=w, i6=(1, .16, .02), i7=(1, .60, .27)).outputs[2]; rnd = n("Attribute", dict(attribute_name="rnd")).outputs["Fac"]; lw = n("LayerWeight", None, Blend=.4).outputs["Facing"]; st = n.math("MULTIPLY", n.math("POWER", w, 1.6), n.math("MULTIPLY", n.math("ADD", .75, n.math("MULTIPLY", rnd, .5)), n.math("SUBTRACT", 22.0, n.math("MULTIPLY", lw, 14.0))))
    M["bulb"] = n.out(n("BsdfPrincipled", None, Base_Color=(.62, .55, .45), Roughness=.08, Emission_Color=hot, Emission_Strength=st, Coat_Weight=1.0))
    im = tex_panels("panels"); n = N("c painted panel"); t = n("TexImage"); t.image = im; n.put(t, "Vector", n("UVMap", dict(uv_map="uv")).outputs[0]); w = wake(n, .05); g = n("TexNoise", None, Vector=n("TexCoord").outputs["Object"], Scale=50, Detail=6).outputs[0]
    M["panel"] = n.out(n("BsdfPrincipled", None, Base_Color=t.outputs[0], Roughness=n.math("ADD", .12, n.math("MULTIPLY", g, .25)), Emission_Color=n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=.6, i6=t.outputs[0], i7=(.55, .20, 1.0)).outputs[2], Emission_Strength=n.math("MULTIPLY", w, 1.15), Coat_Weight=.6, Coat_Roughness=.08))
    # striped cloth: 20 stripes, seams, weave, dirt that runs down, a little snow left near the ribs
    n = N("c canopy"); tc = n("TexCoord"); ob = tc.outputs["Object"]; sp = n("SeparateXYZ", None, Vector=ob); a = n.math("ARCTAN2", sp.outputs[1], sp.outputs[0]); q = n.math("MULTIPLY", n.math("ADD", a, 7.0), NS / TAU); st = n.math("GREATER_THAN", n.math("FRACT", q), .5); st = n.math("SUBTRACT", 1.0, n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", q), .5)), [(.246, 0.0), (.254, 1.0)]))
    ra = n("VectorMath", dict(operation="LENGTH"), i0=n("CombineXYZ", None, X=sp.outputs[0], Y=sp.outputs[1])).outputs["Value"]; run = n("TexNoise", None, Vector=n("CombineXYZ", None, X=n.math("MULTIPLY", a, 24), Y=n.math("MULTIPLY", ra, 9)), Scale=1.6, Detail=6, Roughness=.65).outputs[0]; weave = n("TexNoise", None, Vector=ob, Scale=420, Detail=2).outputs[0]
    c = n("Mix", dict(data_type="RGBA"), i0=st, i6=(.62, .53, .46), i7=(.17, .025, .40)).outputs[2]; c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=1.0, i6=c, i7=n.ramp(run, [(.28, (.42, .38, .42)), (.6, (1, 1, 1))])).outputs[2]
    edge = n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", q), .5)), .25)), [(.004, 1.0), (.009, 0.0)]); c = n("Mix", dict(data_type="RGBA"), i0=n.math("MULTIPLY", edge, .8), i6=c, i7=(.60, .36, .10)).outputs[2]; sn = n("TexNoise", None, Vector=ob, Scale=26, Detail=7, Roughness=.62).outputs[0]; ribs = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("ADD", q, .0)), .5)); snow = n.ramp(n.math("ADD", sn, n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SUBTRACT", ribs, .25)), -.55)), [(.53, 0.0), (.58, 1.0)])
    c = n("Mix", dict(data_type="RGBA"), i0=n.math("MULTIPLY", snow, .85), i6=c, i7=(.72, .76, .84)).outputs[2]; w = wake(n, .0); b = n("BsdfPrincipled", None, Base_Color=c, Roughness=.75, Normal=n("Bump", None, Height=n.math("ADD", n.math("MULTIPLY", weave, .15), n.math("MULTIPLY", snow, 1.0)), Strength=.4, Distance=.0012).outputs[0], Emission_Color=c, Emission_Strength=n.math("MULTIPLY", w, n.math("ADD", .30, n.math("MULTIPLY", ra, .9))), Sheen_Weight=.3); M["canopy"] = n.out(b)
    n = N("c ceiling"); ob = n("TexCoord").outputs["Object"]; sp = n("SeparateXYZ", None, Vector=ob); a = n.math("ARCTAN2", sp.outputs[1], sp.outputs[0]); g = n("TexNoise", None, Vector=ob, Scale=40, Detail=6).outputs[0]; st = n.math("GREATER_THAN", n.math("FRACT", n.math("MULTIPLY", n.math("ADD", a, 7.0), NS / 2 / TAU)), .5); c = n("Mix", dict(data_type="RGBA"), i0=st, i6=(.50, .38, .40), i7=(.16, .03, .36)).outputs[2]; w = wake(n, .1); M["ceiling"] = n.out(n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=.6, i6=c, i7=n.ramp(g, [(.3, (.4, .35, .35)), (.65, (1, 1, 1))])).outputs[2], Roughness=.4, Emission_Color=c, Emission_Strength=n.math("MULTIPLY", w, .5)))
    return M
MI = ["gold", "red", "cream", "violet", "brass", "iron", "planks", "ceiling", "canopy", "mirror"]; ID = {k: i for i, k in enumerate(MI)}
def scroll(g, o, ex, ez, s, turns=1.35, r=.030, m=0):
    """gilded volute in the plane ex, ez, starting at o"""
    t = np.linspace(0, turns * TAU, 34); q = s * .5 * np.exp(-.16 * t); x = q * np.sin(t); z = -q * np.cos(t); P = np.asarray(o) + np.outer(x, ex) + np.outer(z + s * .5, ez); g.tube(P, np.linspace(r, r * .75, 34), m, 6); g.ell(P[-1], (r * 2.0,) * 3, m, None, 8, 6)
def polar(r, a, z): return np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a * r], -1)
def carousel(c, U, at):
    M = materials(); root = bpy.data.objects.new("carousel turn", None); c.objects.link(root); root.location = at; out = []; g = G(); th = np.arange(NS) * TAU / NS
    # platform: planks, rim with mouldings, underside
    g.lathe([(1.2, .55), (5.0, .55)], ax="z", m=ID["planks"], seg=240, smooth=False); g.lathe([(5.0, .552), (5.06, .56), (5.10, .53), (5.06, .50)], ax="z", m=ID["brass"], seg=160); g.lathe([(5.06, .50), (5.02, .47), (5.02, .28), (5.08, .25), (5.06, .20), (4.9, .18), (1.2, .18)], ax="z", m=ID["violet"], seg=160); g.lathe([(5.05, .275), (5.10, .262), (5.10, .235), (5.04, .22)], ax="z", m=ID["gold"], seg=160)
    for k in range(60): a = k * TAU / 60; g.ell(polar(5.03, np.array(a), .375), (.018, .10, .055), ID["gold" if k % 3 else "cream"], Rz(a), 12, 7)
    # middle: 10-sided case with mirrors and pictures, cornices
    N10 = 10; PQ = []; PU = []; PR = []
    def pic(q, k, ring, cut=0.0): u0, v0 = (k % 5) / 5, 1 - (k // 5 + 1) / 4; e = .004; d = .2 * cut; PQ.append(q); PU.append(np.array([[u0 + e + d, v0 + e], [u0 + .2 - e - d, v0 + e], [u0 + .2 - e - d, v0 + .25 - e], [u0 + e + d, v0 + .25 - e]])); PR.append(ring)
    for k in range(N10):
        a = (k + .5) * TAU / N10; R = Rz(a); f = lambda x, y, z: R @ np.array([x, y, z]); w = 2 * 1.40 * np.tan(np.pi / N10); g.box(f(1.34, 0, 2.6), (.10, w, 4.2), ID["red"], R)
        for y in (-1, 1): g.tube(np.stack([f(1.44, y * (w * .5 - .06), z) for z in (.55, 1, 2, 3, 4, 4.45)]), .045, ID["gold"], 8)
        g.box(f(1.41, 0, .78), (.10, w - .1, .40), ID["violet"], R); g.box(f(1.46, 0, .98), (.10, w - .04, .05), ID["gold"], R); g.box(f(1.42, 0, 3.55), (.10, w - .10, .05), ID["gold"], R); g.box(f(1.44, 0, 4.42), (.16, w, .08), ID["gold"], R); g.ell(f(1.47, 0, .78), (.02, .22, .11), ID["gold"], R, 14, 8)
        z0, z1, hw = 1.08, 3.10, w * .5 - .13; pts = [(-hw, z0), (hw, z0), (hw, z1)] + [(hw * np.cos(t), z1 + hw * .9 * np.sin(t)) for t in np.linspace(.2, np.pi - .2, 9)] + [(-hw, z1)]; V = np.array([f(1.395, y, z) for y, z in pts]); cen = V.mean(0); n_ = len(V)
        if k % 2 == 0: g.add(np.vstack([cen, V]), np.array([[0, i + 1, (i + 1) % n_ + 1] for i in range(n_)]), ID["mirror"], False)
        else:
            q = np.array([f(1.397, y, z) for y, z in ((-hw, z0), (hw, z0), (hw, z1 + .3), (-hw, z1 + .3))]); pic(q, (k * 3) % 20, .62, .36)
        g.tube(np.vstack([V, V[:1], V[1:2]]), .028, ID["gold"], 6); q = np.array([f(1.40, y, z) for y, z in ((-hw, 3.62), (hw, 3.62), (hw, 4.32), (-hw, 4.32))]); pic(q, (k * 7 + 2) % 20, .5)
        for y in (-1, 1): scroll(g, f(1.47, y * .06, 3.30), f(0, y, 0), np.array([0, 0, 1.0]), .24, 1.2, .018)
    # ceiling, beams, shafts with cranks
    g.lathe([(1.3, 4.66), (5.3, 4.66)], ax="z", m=ID["ceiling"], seg=160)
    for k in range(NS):
        a = th[k]; R = Rz(a); g.box(R @ [3.3, 0, 4.58], (3.9, .10, .14), ID["cream"], R, .015); g.box(R @ [3.3, 0, 4.49], (3.9, .13, .03), ID["gold"], R, .01)
        if k % 2 == 0: g.tube(np.stack([R @ [x, .10, 4.38] for x in np.linspace(1.4, 5.0, 4)]), .026, ID["iron"], 8)
    for r in (2.0, 3.35, 4.75): g.lathe([(r - .03, 4.50), (r + .03, 4.50), (r + .03, 4.45), (r - .03, 4.45), (r - .03, 4.50)], ax="z", m=ID["gold"], seg=100)
    # rounding board: 20 pictures in gilded frames
    z0, z1, r0, r1 = 4.50, 5.52, 5.26, 5.44; hw = r0 * np.tan(np.pi / NS); g.lathe([(5.15, 4.66), (5.2, 4.5), (5.3, 4.44), (5.34, 4.50)], ax="z", m=ID["gold"], seg=160); g.lathe([(5.40, 5.50), (5.50, 5.53), (5.52, 5.60), (5.44, 5.64), (5.2, 5.66)], ax="z", m=ID["gold"], seg=160)
    for k in range(NS):
        a = th[k] + np.pi / NS; R = Rz(a); f = lambda x, y, z: R @ np.array([x, y, z]); v = np.array([.0, 0, 1.0]); X = lambda z: r0 + (r1 - r0) * (z - z0) / (z1 - z0); H = hw - .02
        g.boxes([f(X(5.0) - .03, 0, 5.0)], [(.05, 2 * hw, 1.02)], (R @ Ry(.174))[None], .01, ID["violet"]); q = np.array([f(X(z) + .012, y, z) for y, z in ((-H + .16, 4.64), (H - .16, 4.64), (H - .16, 5.40), (-H + .16, 5.40))]); pic(q, k, .32)
        L = np.array([f(X(z) + .03, y, z) for y, z in ((-H + .15, 4.63), (H - .15, 4.63), (H - .15, 5.41), (-H + .15, 5.41))]); 
        for i in range(4): g.tube(np.linspace(L[i], L[(i + 1) % 4], 5), .034, ID["gold"], 8)
        for i in range(4): g.ell(L[i], (.06,) * 3, ID["gold"], None, 10, 7)
        b = a + np.pi / NS; R2 = Rz(b); h = lambda x, y, z: R2 @ np.array([x, y, z]); rj = r0 / np.cos(np.pi / NS)          # joint: shield with an oval mirror, leaves, volutes, a drop
        g.ell(h(rj + .07, 0, 5.04), (.075, .185, .42), ID["gold"], R2 @ Ry(.17), 20, 12); g.ell(h(rj + .115, 0, 5.05), (.055, .115, .24), ID["mirror"], R2 @ Ry(.17), 20, 12); g.ell(h(rj + .20, 0, 5.72), (.05, .15, .20), ID["gold"], R2, 14, 9); g.ell(h(rj + .245, 0, 5.72), (.03, .075, .10), ID["red"], R2, 12, 8)
        for y in (-1, 1):
            scroll(g, h(rj + .19, y * .10, 5.60), R2 @ [0, y, 0], np.array([0, 0, 1.0]), .34, 1.3, .028); scroll(g, h(rj + .10, y * .16, 4.62), R2 @ [0, y, 0], np.array([0, 0, 1.0]), .22, 1.2, .020)
            for j in range(4): t = j / 3; p = h(rj + .20, y * (.05 + .10 * t), 5.88 + .13 * (1 - t)); g.boxes([p], [(.03, .045, .19)], (R2 @ Rx(-y * (.25 + .75 * t)))[None], .014, ID["gold"])
        g.ell(h(rj + .22, 0, 6.05), (.042,) * 3, ID["gold"], None, 10, 7)
        for j in range(5): ang = b + (j + .5) * TAU / NS / 5; p = polar(5.29, np.array(ang), 4.30); g.tube([p + [0, 0, .16], p + [0, 0, .06], p, p - [0, 0, .10]], [.012, .020, .040, .030], ID["gold"], 7)      # tassels
    # valance: scalloped cloth under the board
    nu = 400; u = np.linspace(0, TAU, nu + 1); sc = np.abs(np.sin(u * NS * 2.5 )) ; v = np.linspace(0, 1, 5)[:, None]; X = np.stack([(5.27 + .02 * np.sin(u * 150)) * np.cos(u) * (1 + 0 * v), (5.27 + .02 * np.sin(u * 150)) * np.sin(u) * (1 + 0 * v), 4.50 - v * (.10 + .10 * sc)], -1); g.grid(X, ID["red"]); g.tube(X[-1], .014, ID["gold"], 5)
    # canopy: sagging between the ribs
    nr = 26; u = np.linspace(0, TAU, NS * 12 + 1); v = np.linspace(0, 1, nr)[:, None]; rr = 5.40 + (1.0 - 5.40) * v; sag = np.abs(np.sin(u * NS / 2)) ** .8; zz = 5.62 + 2.75 * (v ** 1.0 * .72 + .28 * v ** 2.6) - .16 * sag * np.sin(np.pi * np.clip(v * .95 + .05, 0, 1)); g.grid(np.stack([rr * np.cos(u), rr * np.sin(u), zz + 0 * u], -1), ID["canopy"])
    ribs = lambda t: 5.62 + 2.75 * (t * .72 + .28 * t ** 2.6)
    for a in th: t = np.linspace(0, 1, 16); g.tube(np.stack([(5.40 - 4.4 * t) * np.cos(a), (5.40 - 4.4 * t) * np.sin(a), ribs(t) + .015], -1), .026, ID["gold"], 6)
    # small drum and the crown
    g.lathe([(1.02, 8.32), (1.14, 8.36), (1.16, 8.44), (1.05, 8.50), (1.0, 8.55), (1.0, 8.80), (1.05, 8.85), (1.18, 8.90), (1.18, 8.98), (1.0, 9.02), (.2, 9.04)], ax="z", m=ID["gold"], seg=60)
    for k in range(10):
        a = (k + .5) * TAU / 10; q = np.stack([polar(1.02, np.array(a + s_ * .26), z) for s_, z in ((-1, 8.56), (1, 8.56), (1, 8.80), (-1, 8.80))]); pic(q, (k * 3 + 1) % 20, .1); a = k * TAU / 10; g.ell(polar(1.04, np.array(a), 8.68), (.04, .05, .15), ID["cream"], Rz(a), 10, 7); t = np.linspace(0, 1, 14); g.tube(np.stack([(1.08 + .16 * np.sin(t * np.pi * .8) - 1.04 * t ** 2.4) * np.cos(a), (1.08 + .16 * np.sin(t * np.pi * .8) - 1.04 * t ** 2.4) * np.sin(a), 8.98 + .80 * t ** .8], -1), .040, ID["gold"], 8)
        b = a + TAU / 20; g.tube([polar(1.12, np.array(b), 8.96), polar(1.18, np.array(b), 9.14), polar(1.20, np.array(b), 9.24)], [.05, .032, .01], ID["gold"], 7); g.ell(polar(1.21, np.array(b), 9.29), (.045,) * 3, ID["mirror"], None, 10, 7)
    g.ell((0, 0, 9.42), (.55, .55, .34), ID["red"], None, 24, 14); g.ell((0, 0, 9.84), (.14, .14, .13), ID["gold"], None, 18, 12); g.tube([(0, 0, 9.9), (0, 0, 10.45)], .018, ID["brass"], 7)
    # poles: twisted brass outside, plain below the ceiling
    AN = []
    for ring, (r, off) in enumerate(((4.12, 0.0), (2.72, .5))):
        for k in range(10):
            a = (k + off) * TAU / 10; z = np.linspace(.55, 4.6, 200); t = np.linspace(0, TAU, 16, endpoint=False); rad = .050 * (1 + .20 * np.cos(2 * t[None] - z[:, None] * 26)); P = polar(r, np.array(a), 0.0); X = np.stack([P[0] + rad * np.cos(t), P[1] + rad * np.sin(t), z[:, None] + 0 * rad], -1); i, j = np.meshgrid(np.arange(199), np.arange(16), indexing="ij"); x = i * 16 + j; y = i * 16 + (j + 1) % 16; g.add(X.reshape(-1, 3), np.stack([x, y, y + 16, x + 16], -1).reshape(-1, 4), ID["brass"])
            g.lathe([(.11, .55), (.11, .60), (.07, .64), (.055, .70)], P, "z", ID["gold"], 14); g.lathe([(.05, 4.20), (.09, 4.28), (.11, 4.42)], P, "z", ID["gold"], 14); AN.append((ring, k, r, a))
    out.append(g.obj("carousel body", c, [M[k] for k in MI], U)); out.append(uvquad("carousel pictures", np.array(PQ) * U, np.array(PU), c, M["panel"], np.array(PR)))
    # bulbs, ring by ring from the top
    B = []; add = lambda P, r_, d: B.append((np.asarray(P, float).reshape(-1, 3), r_, d)); cir = lambda n_, r, z, o=0.: polar(r, (np.arange(n_) + o) * TAU / n_, z)
    add(cir(20, 1.21, 8.94), .0, 1); add([[0, 0, 10.5]], -.02, 1.6); add(cir(10, 1.20, 8.40), .03, 1)
    for j, t in enumerate(np.linspace(.06, .95, 9)): add(np.stack([(5.40 - 4.4 * t + .02) * np.cos(th), (5.40 - 4.4 * t + .02) * np.sin(th), ribs(t) + .075 + 0 * th], -1), .08 + .20 * (1 - t), .85)
    add(cir(100, 5.55, 5.58), .32, 1); add(cir(100, 5.38, 4.47), .42, 1)
    for j, r in enumerate(np.linspace(1.75, 5.0, 8)): add(polar(r, th, 4.455), .50 - .015 * j, .9)
    add(polar(1.52, (np.arange(40)) * TAU / 40, 4.36), .52, .8); add(polar(1.54, np.arange(30) * TAU / 30, 1.04), .85, .8)
    for y in (2.0, 2.5, 3.0, 1.5): add(polar(1.52, np.arange(10) * TAU / 10, y), .6 + .1 * (3 - y), .8)
    add(cir(120, 5.10, .325), 1.0, .85); rng = np.random.default_rng(3); P = np.concatenate([b[0] for b in B]); ring = np.concatenate([np.full(len(b[0]), b[1]) for b in B]); rad = np.concatenate([np.full(len(b[0]), b[2]) for b in B]) * .052; rnd = rng.random(len(P)); rnd[rng.random(len(P)) < .012] = -1.42
    u = np.linspace(0, TAU, 9)[:-1]; v = np.linspace(0, np.pi, 7); S_ = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), 0 * u + 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(6), np.arange(8), indexing="ij"); x = (i * 8 + j).ravel(); y = (i * 8 + (j + 1) % 8).ravel(); F = np.stack([x, x + 8, y + 8, y], -1)
    V = (P[:, None] + S_[None] * rad[:, None, None]).reshape(-1, 3) * U; Q = (F[None] + np.arange(len(P))[:, None, None] * len(S_)).reshape(-1, 4); o = quads("carousel lights", V, Q, c, M["bulb"]); o.data.attributes.new("ring", "FLOAT", "POINT").data.foreach_set("value", np.repeat(ring, len(S_)).astype(np.float32)); o.data.attributes.new("rnd", "FLOAT", "POINT").data.foreach_set("value", np.repeat(rnd, len(S_)).astype(np.float32)); out.append(o); print("bulbs", len(P))
    # pennant at the very top
    nx = 18; m = pbr("c pennant", (.45, .02, .30), .6); X = np.stack(np.meshgrid(np.linspace(0, 1, nx), np.linspace(-1, 1, 5), indexing="ij"), -1).reshape(-1, 2); i, j = np.meshgrid(np.arange(nx - 1), np.arange(4), indexing="ij"); x = (i * 5 + j).ravel(); F = np.stack([x, x + 5, x + 6, x + 1], -1)
    # riding animals
    m = carved(); S1 = ["reindeer", "bear", "fox", "hare", "owl", "white_reindeer", "walrus", "wolf", "brown_bear", "hare"]; S2 = ["wolf", "white_reindeer", "hare", "brown_bear", "reindeer", "fox", "owl", "bear", "fox", "walrus"]; me = {}; rides = []
    for ring, k, r, a in AN:
        n_ = (S1, S2)[ring][k]
        if n_ not in me: P, Q, C = animals.get(n_); o = quads("ride " + n_, P * U, Q, c, m); o.data.color_attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", C.astype(np.float32).ravel()); me[n_] = o.data; bpy.data.objects.remove(o)
        o = bpy.data.objects.new(f"ride {ring} {k} {n_}", me[n_]); c.objects.link(o); s_ = (1.04, .80)[ring] * (1.06 if n_ in ("hare", "fox") and ring == 0 else 1.0); xs = np.empty(len(me[n_].vertices) * 3, np.float32); me[n_].vertices.foreach_get("co", xs); s_ = min(s_, (2.42, 1.46)[ring] / float(np.ptp(xs[0::3]) / U)); o.scale = (s_,) * 3; o.rotation_euler = (0, 0, a + np.pi / 2); o.location = polar(r, np.array(a), (1.68, 1.42)[ring]) * U; o["ring"] = ring; o["k"] = k; o["z"] = (1.68, 1.42)[ring]; rides.append(o)
    for o in out:
        n_ = len(o.data.vertices); q = np.empty(n_ * 3, np.float32); o.data.vertices.foreach_get("co", q); q = q.reshape(-1, 3); q[:, 2] = squash(q[:, 2] / U) * U; o.data.vertices.foreach_set("co", q.ravel()); o.data.update()
    for o in out + rides: o.parent = root
    return root, rides, M
def squash(z):
    """the hall under the canopy is lower than first drawn"""
    return np.interp(z, [-1, 1.2, 4.0, 20], [-1, 1.2, 3.25, 19.25])
# ------------------------------------------------------------ turning: starts with weight at 33.2
_t = np.arange(0, 62, 1 / 120); _w = 24.0 * S(33.22, 35.4, _t); _a = np.cumsum(_w) / 120                # degrees, seen from above against the clock
def angle(t): return np.interp(t, _t, _a)
def fc_linear(id_, ip="LINEAR"):
    for la in id_.animation_data.action.layers:
        for st in la.strips:
            for b in st.channelbags:
                for f in b.fcurves:
                    for q in f.keyframe_points: q.interpolation = ip
def animate(root, rides, U, start=-40.0):
    T = np.r_[0, np.arange(33.1, 36.0, 1 / 15), 36.5, 60.0]
    for t in T: root.rotation_euler = (0, 0, np.radians(start + angle(t))); root.keyframe_insert("rotation_euler", index=2, frame=t * FPS)
    fc_linear(root); T = np.r_[0, np.arange(33.1, 39, 1 / 12), np.arange(39, 60.1, 1 / 4)]
    for o in rides:
        ph = o["k"] * 2.51 + o["ring"] * 1.3
        for t in T: o.location[2] = (o["z"] + (.19, .17)[o["ring"]] * np.sin(ph + np.radians(angle(t)) * 3.6)) * U; o.keyframe_insert("location", index=2, frame=t * FPS)
        fc_linear(o, "BEZIER")
