"""the astronaut: distance fields to meshes, posed in real metres, kneeling. Parts: legs, upper body with pack and left arm, head, right arm in three pieces"""
from base import *
import openvdb
_src = open(HERE + "suit.py").read(); KEYSRC = _src[_src.index("def cap("):_src.rindex("# movement ---")] + str(S)
def cap(P, a, b, ra, rb, puff=None, seed=0, sq=None):
    """round limb; puff = (depth, length of one fold)"""
    a, b = np.asarray(a, float), np.asarray(b, float); ba = b - a; L = np.linalg.norm(ba); h = ((P - a) @ ba) / L ** 2; hc = np.clip(h, 0, 1); q = P - a - hc[:, None] * ba; r = ra + (rb - ra) * hc
    if sq is not None: q = q * np.asarray(sq)
    if puff: w = vn(P, 7, seed) * .55 + vn(P, 17, seed + 3) * .22; r = r + puff[0] * (np.abs(np.sin(np.pi * (h * L / puff[1] + w))) ** .55 - .7) * ss(-.12, .06, h) * (1 - ss(.94, 1.12, h))
    return np.linalg.norm(q, axis=1) - r
def bx(P, c_, s, r, R_=None):
    q = P - np.asarray(c_, float); q = q if R_ is None else q @ R_; q = np.abs(q) - (np.asarray(s, float) / 2 - r); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def ell(P, c_, r): r = np.asarray(r, float); q = (P - np.asarray(c_, float)); k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / r ** 2, axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def su(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def creases(P, seed=0):
    """pinched folds 0..1, as thick cloth breaks"""
    q = (P + .024 * np.stack([vn(P, 9, seed + 1), vn(P, 9, seed + 2), vn(P, 9, seed + 3)], 1)) * [1, 1, 1.7]; r = lambda sc, k: np.clip(1 - 1.9 * np.abs(vn(q, sc, seed + k)), 0, 1); return .66 * r(8.0, 4) ** 2.0 + .26 * r(16, 6) ** 1.8 + .06 * r(37, 8) ** 2
def seams(P, L):
    """distance to the nearest seam and length along it; L: (a, b, side, radius, rings at share of the length)"""
    bd = np.full(len(P), 9.0); D = np.full(len(P), .09); A = np.zeros(len(P))
    for a, b, ref, r, rings in L:
        a, b, ref = np.asarray(a, float), np.asarray(b, float), np.asarray(ref, float); ln = np.linalg.norm(b - a); ax = (b - a) / ln; h = (P - a) @ ax; q = P - a - h[:, None] * ax; ref = ref - ax * (ax @ ref); ref /= np.linalg.norm(ref); n = np.cross(ax, ref); o = np.abs(np.linalg.norm(q, axis=1) - r) + np.maximum(0, -h) + np.maximum(0, h - ln); s = np.abs(q @ n); al = h.copy(); an = np.arctan2(q @ n, q @ ref) * r
        for g in rings: t = np.abs(h - g * ln); w = t < s; s = np.where(w, t, s); al = np.where(w, an, al)
        k = o < bd; bd[k] = o[k]; D[k] = s[k]; A[k] = al[k]
    return D, A
def sdf(name, fn, lo, hi, h, c, mats, zone=None, fine=.0035, dust=None, fold=0.0, calm=None, sew=None, seed=0):
    """mesh of a field; zone(P) gives a material tint, dust(P) the dirt 0..1. Points in real metres, mesh in globe metres"""
    import inspect, hashlib; ck = CACHE + "sdf_" + name.replace(" ", "_") + "_" + hashlib.md5((KEYSRC + str((lo, hi, h, fine, fold, seed))).encode()).hexdigest()[:10] + ".npz"; lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    if os.path.exists(ck):
        z = np.load(ck); o = quads(name, z["V"], z["Q"], c, mats); attr(o, "tint", z["t"]); attr(o, "dust", z["d"]); attr(o, "seam", z["s"]); attr(o, "along", z["l"]); return o
    n = np.ceil((hi - lo) / h).astype(int) + 1; ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]; D = np.empty(n, np.float32)
    for i in range(0, n[0], 24):
        X, Y, Z = np.meshgrid(ax[0][i:i + 24], ax[1], ax[2], indexing="ij"); P = np.stack([X, Y, Z], -1).reshape(-1, 3); d = fn(P); m = np.abs(d) < .03
        if fine: d[m] += fine * (.6 * fbm(P[m], 16, 3, 5) + .55 * (1 - 2 * np.abs(vn(P[m], 11, 8))) )
        if fold: d[m] -= fold * (creases(P[m], seed) - .27) * (calm(P[m]) if calm else 1)
        if sew: s_, l_ = seams(P[m], sew); d[m] += .0050 * np.exp(-(s_ / .0062) ** 2) - .0016 * np.sin(l_ * 2 * np.pi / .030) * np.exp(-((s_ - .017) / .009) ** 2)
        D[i:i + 24] = d.reshape(X.shape)
    g = openvdb.FloatGrid(1.0); g.copyFromArray(D); V, Q = g.convertToQuads(0.0); V = V * h + lo; o = quads(name, V * S, Q[:, ::-1], c, mats)
    f = V[Q[:, 0]]; nn = np.cross(V[Q[:, 1]] - f, V[Q[:, 2]] - f); 
    if (f * nn).sum() > 0: pass
    o.data.flip_normals() if (np.einsum("ij,ij->", f - V.mean(0), nn) > 0) else None
    t_ = np.asarray(zone(V) if zone else np.ones((len(V), 3)), np.float32); d_ = np.asarray(np.clip(dust(V), 0, 1) if dust else np.zeros(len(V)), np.float32); fl = np.zeros(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", fl); fq = fl.reshape(-1, 4); cn = np.maximum(np.bincount(fl, minlength=len(V)), 1)
    for _ in range(2): t_ = np.stack([np.bincount(fl, np.repeat(t_[fq, k].mean(1), 4), len(V)) / cn for k in range(3)], 1).astype(np.float32)
    s_, l_ = seams(V, sew) if sew else (np.full(len(V), .09), np.zeros(len(V))); s_ = np.minimum(s_, .09).astype(np.float32); l_ = l_.astype(np.float32)
    np.savez(ck, V=(V * S).astype(np.float32), Q=fl.reshape(-1, 4), t=t_, d=d_, s=s_, l=l_); attr(o, "seam", s_); attr(o, "along", l_)
    attr(o, "tint", t_); attr(o, "dust", d_); return o
WHITE, GREY, DARK, RED, BLUE = (1, .985, .955), (.42, .43, .45), (.055, .055, .06), (.52, .035, .03), (.30, .36, .46)
def paint(V, *z):
    c = np.tile(np.array(WHITE, np.float32), (len(V), 1))
    for m, col in z: c[m] = col
    return c
def fabric(name="suit cloth", weave=1.0):
    n = N(name); ob = n("TexCoord").outputs["Object"]; t = n("Attribute", dict(attribute_name="tint")).outputs["Color"]; du = n("Attribute", dict(attribute_name="dust")).outputs["Fac"]; a = n("TexNoise", None, Vector=ob, Scale=70, Detail=7, Roughness=.68).outputs[0]; b = n("TexNoise", None, Vector=ob, Scale=18, Detail=5).outputs[0]
    pt = n("NewGeometry").outputs["Pointiness"]; cre = n.ramp(pt, [(.42, 1.0), (.50, 0.0)])
    se, lo_ = n("Attribute", dict(attribute_name="seam")).outputs["Fac"], n("Attribute", dict(attribute_name="along")).outputs["Fac"]; line = n.ramp(n.math("MULTIPLY", se, 100.0), [(.12, 1.0), (.60, 0.0)])      # the seam itself
    row = n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", se, .0115)), .0017); st = n.math("MULTIPLY", row, n.math("GREATER_THAN", n.math("SINE", n.math("MULTIPLY", lo_, 2 * math.pi / .013)), -.35))      # two rows of stitches beside it
    f = n.ramp(n.math("ADD", n.math("ADD", n.math("ADD", n.math("MULTIPLY", du, 1.35), n.math("MULTIPLY", cre, .45)), n.math("MULTIPLY", line, .55)), n.math("MULTIPLY", n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", b, .5)), .55), 1.25)), [(.10, .04), (.80, .93)])
    base = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), Factor=1.0, A=t, B=(.76, .755, .74)).outputs["Result"]; col = n("Mix", dict(data_type="RGBA"), Factor=f, A=base, B=(.088, .080, .072)).outputs["Result"]; col = n("Mix", dict(data_type="RGBA"), Factor=n.math("MULTIPLY", st, .55), A=col, B=(.30, .29, .27)).outputs["Result"]
    w1 = n("TexWave", dict(bands_direction="Z"), Vector=ob, Scale=820, Distortion=.4).outputs[1]; w2 = n("TexWave", dict(bands_direction="X"), Vector=ob, Scale=820, Distortion=.4).outputs[1]
    hh = n.math("ADD", n.math("MULTIPLY", n("TexNoise", None, Vector=ob, Scale=120, Detail=6, Roughness=.62).outputs[0], 1.0), n.math("MULTIPLY", n.math("ADD", w1, w2), .05 * weave)); hh = n.math("ADD", hh, n.math("MULTIPLY", st, .35))
    vz = n("VectorMath", dict(operation="ADD"), i0=ob, i1=n("VectorMath", dict(operation="SCALE"), i0=n("TexNoise", None, Vector=ob, Scale=26, Detail=3).outputs[1], Scale=.022).outputs[0]).outputs[0]
    wr = n("TexNoise", dict(noise_dimensions="3D", noise_type="RIDGED_MULTIFRACTAL"), Vector=n("Mapping", None, Vector=vz, Scale=(1, 1, 1.9)), Scale=30, Detail=3, Roughness=.5).outputs[0]; b1 = n("Bump", None, Height=wr, Strength=1.0, Distance=.008).outputs[0]
    return n.out(n("BsdfPrincipled", None, Base_Color=col, Roughness=.82, Sheen_Weight=.15, Specular_IOR_Level=.25, Normal=n("Bump", None, Height=hh, Strength=.5, Distance=.0016, Normal=b1).outputs[0]))
def metal(name="alu", col=(.62, .62, .63), ro=.32):
    n = N(name); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=60, Detail=8, Roughness=.7).outputs[0]; return n.out(n("BsdfPrincipled", None, Base_Color=n("Mix", dict(data_type="RGBA"), Factor=n.ramp(a, [(.45, 0.0), (.75, .7)]), A=col, B=(.16, .15, .14)).outputs["Result"], Metallic=.9, Roughness=n.math("ADD", ro - .15, n.math("MULTIPLY", a, .4)), Normal=n("Bump", None, Height=a, Strength=.15, Distance=.001).outputs[0]))
def star_png():
    """the big glass star as the visor shows it: five points, seams, a soft glow"""
    f = HERE + "tex/star.png"; q = np.linspace(-1, 1, 512); X, Y = np.meshgrid(q, -q); a = np.arctan2(X, Y); r = np.hypot(X, Y); k = 2 * np.pi / 5; m = np.abs((a + k / 2) % k - k / 2); ro, ri = .82, .315
    A = np.array([0, ro]); B = np.array([np.sin(k / 2) * ri, np.cos(k / 2) * ri]); px, py = r * np.sin(m), r * np.cos(m); e = B - A; nx, ny = -e[1], e[0]; ln = np.hypot(nx, ny); d = ((px - A[0]) * nx + (py - A[1]) * ny) / ln; d = d if d[256, 256] < 0 else -d
    v = (1 - ss(-.012, .012, d)) * (np.where(((a + k / 2) % k - k / 2) > 0, .16, .62) + 1.0 * np.exp(-((d + .030) / .026) ** 2) + .55 * np.exp(-(r / .15) ** 2)) + .26 * np.exp(-np.maximum(d, 0) / .06) * (1 - ss(.8, 1.0, r)); v = np.clip(v / 1.5, 0, 1); im = bpy.data.images.new("star", 512, 512); px_ = np.ones((512, 512, 4), np.float32); px_[..., :3] = v[::-1, :, None]; im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(px_.ravel()); im.filepath_raw = f; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); return f
VR = np.array([.148, .150, .140])                      # visor half sizes, real metres
def visor_mat():
    n = N("gold visor"); ob = n("TexCoord").outputs["Object"]; sc = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=(30, 30, 420), Rotation=(.3, .5, .2)), Scale=2, Detail=4).outputs[0]; a = n("TexNoise", None, Vector=ob, Scale=55, Detail=8, Roughness=.7).outputs[0]
    z = n("SeparateXYZ", None, Vector=ob).outputs[2]; low = n.ramp(n.math("ADD", n.math("MULTIPLY", z, -22.0), n.math("MULTIPLY", a, .9)), [(.62, 0.0), (1.25, .55)])
    gold = n("BsdfPrincipled", None, Base_Color=(.95, .56, .16), Metallic=1.0, Roughness=n.math("ADD", .035, n.math("MULTIPLY", n.ramp(a, [(.5, 0.0), (.8, 1.0)]), .20)), Coat_Weight=.6, Coat_Roughness=.03, Normal=n("Bump", None, Height=sc, Strength=.02).outputs[0]); dust = n("BsdfDiffuse", None, Color=(.20, .185, .17))
    dim = n("Value"); dim.name = "gold dim"; s = n("MixShader", None, Fac=low, i1=n("MixShader", None, Fac=dim.outputs[0], i1=gold, i2=n("BsdfPrincipled", None, Base_Color=(.012, .012, .016), Roughness=.12)), i2=dust)      # the gold gets dark behind the star
    # a true mirror picture: the angle between the surface and the eye gives the place, so the star bends with the ball. BK = how strongly
    g = n("NewGeometry"); dt = n.math("MINIMUM", n("VectorMath", dict(operation="DOT_PRODUCT"), i0=g.outputs["Normal"], i1=g.outputs["Incoming"]).outputs["Value"], .99999); tv = n("VectorMath", dict(operation="SUBTRACT"), i0=g.outputs["Normal"], i1=n("VectorMath", dict(operation="SCALE"), i0=g.outputs["Incoming"], Scale=dt).outputs[0]).outputs[0]
    cm = n("SeparateXYZ", None, Vector=n("VectorTransform", dict(vector_type="VECTOR", convert_from="WORLD", convert_to="CAMERA"), i0=tv).outputs[0]); th = n.math("ARCCOSINE", dt); f = n.math("DIVIDE", n.math("DIVIDE", n.math("TANGENT", n.math("MULTIPLY", th, BK)), BK), n.math("MAXIMUM", n.math("SINE", th), .0001))
    cx, cz, st = n("Value"), n("Value"), n("Value"); cx.name, cz.name, st.name = "star x", "star z", "star light"; k = 1 / (2 * STARW)
    uv = n("CombineXYZ", None, i0=n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", n.math("MULTIPLY", cm.outputs[0], f), cx.outputs[0]), k), .5), i1=n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", n.math("MULTIPLY", cm.outputs[1], f), cz.outputs[0]), k), .5)); im = n("TexImage"); im.image = bpy.data.images.load(star_png()); im.image.colorspace_settings.name = "Non-Color"; im.image.pack(); im.extension = "CLIP"; n.t.links.new(uv.outputs[0], im.inputs[0])
    e = n("Emission", None, Color=(.34, .64, 1.0), Strength=n.math("MULTIPLY", n.math("MULTIPLY", im.outputs[0], st.outputs[0]), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n("LightPath").outputs["Is Diffuse Ray"]), n.math("SUBTRACT", 1.0, n.math("MULTIPLY", low, .8))))); return n.out(n("AddShader", None, i0=s, i1=e))
BK, STARW = .70, 1.16      # bend of the mirror ball; half size of the star picture in its angle units (tips at 0.8)
def star_moves(hd, Vc):
    """the star slides from the upper edge into the middle of the opening and stays there: computed from the film camera"""
    s = bpy.context.scene; nt = bpy.data.materials["gold visor"].node_tree.nodes; al = az(6) + math.pi / 2; R6 = np.array([[math.cos(al), -math.sin(al), 0], [math.sin(al), math.cos(al), 0], [0, 0, 1]]); X, Y, L = [], [], []
    for t in np.arange(25.40, 27.01, .05):
        f = t * 60; s.frame_set(int(f)); bpy.context.view_layer.update(); M = np.array(hd.matrix_world); p = R6 @ (M[:3, :3] @ (Vc * S) + M[:3, 3]) + GLOBES[6]; N_ = R6 @ M[:3, :3] @ np.array([0, -1.0, -.05]); N_ /= np.linalg.norm(N_); cam, aim = camera(int(f)); I = cam - p; I /= np.linalg.norm(I); C3 = look(cam, aim); T = (N_ - I * (N_ @ I)) @ C3; an = np.arccos(np.clip(N_ @ I, -1, 1)); q = T[:2] / max(1e-6, np.linalg.norm(T)) * np.tan(min(an, 1.45) * BK) / BK
        up_ = 1.9 * (1 - ss(25.48, 25.82, t)); X.append((t, float(q[0] * .86 + .08))); Y.append((t, float(q[1] * .86 + .10 + up_))); L.append((t, float(5.0 * ss(25.45, 25.75, t))))
        if abs(t * 5 - round(t * 5)) < .01: print("visor at", round(t, 2), "faces the eye off by", round(np.degrees(an)), "deg, star at", round(X[-1][1], 2), round(Y[-1][1], 2))
    for nm, v in (("star x", X), ("star z", Y), ("star light", L), ("gold dim", [(t_, .72 * l_ / 5.0) for t_, l_ in L])): key(nt[nm].outputs[0], "default_value", v, interp="LINEAR")
def bone(a, b, up):
    """rotation with x from a to b, z towards up"""
    x = b - a; x = x / np.linalg.norm(x); z = up - x * (up @ x); z /= np.linalg.norm(z); return np.stack([x, np.cross(z, x), z], 1)
HIPR, HIPL, KR, KL = [np.array(v) for v in [(-.115, .06, .56), (.115, .05, .57), (-.17, -.06, .125), (.19, -.39, .565)]]
WAIST = np.array([0, .05, .66]); SHR, SHL = np.array([-.245, -.135, 1.075]), np.array([.245, -.135, 1.075]); NECK = np.array([0, -.165, 1.20]); L1, L2 = .335, .315
def suit(c):
    t0 = time.time(); cl = fabric(); al = metal(); rub = pbr("rubber", (.045, .045, .05), .6); root = bpy.data.objects.new("astronaut", None); c.objects.link(root); root.matrix_basis = Matrix.Translation(H.tolist()) @ Matrix.Rotation(TURN, 4, "Z"); up = bpy.data.objects.new("astronaut upper", None); c.objects.link(up); up.parent = root; up.location = WAIST * S; up.rotation_mode = "XYZ"
    def legs(P):
        d = su(cap(P, HIPR, HIPL, .165, .165), cap(P, HIPR, KR, .148, .122, (.016, .085), 1), .06); d = su(d, cap(P, HIPL, KL, .148, .122, (.016, .085), 2), .06); d = su(d, cap(P, WAIST - [0, 0, .06], WAIST + [0, 0, .02], .185, .185, (.010, .05), 3, (.86, 1, 1)), .05)
        d = su(d, cap(P, KR, (-.17, .34, .155), .120, .095, (.013, .075), 4), .03); d = su(d, cap(P, KL, (.19, -.375, .20), .120, .098, (.013, .075), 5), .03); d = np.minimum(d, ell(P, KR + [0, -.03, -.01], (.115, .11, .115))); d = np.minimum(d, ell(P, KL + [0, -.035, .0], (.112, .10, .12)))
        return np.minimum(d, boots(P))
    def boots(P):
        a = rx(np.radians(-68)); d = bx(P, (-.17, .425, .150), (.135, .30, .105), .048, a); d = su(d, cap(P, (-.17, .33, .16), (-.17, .41, .19), .098, .088), .05); d = np.minimum(d, bx(P, np.array([-.17, .425, .150]) + a @ [0, 0, -.062], (.150, .325, .036), .016, a))
        d2 = bx(P, (.19, -.445, .085), (.135, .31, .11), .050); d2 = su(d2, cap(P, (.19, -.375, .13), (.19, -.375, .24), .092, .100), .06); d2 = np.minimum(d2, bx(P, (.19, -.445, .024), (.152, .335, .044), .018)); return np.minimum(d, d2)
    def zl(V):
        a = rx(np.radians(-68)); s1 = np.abs(bx(V, np.array([-.17, .425, .150]) + a @ [0, 0, -.062], (.150, .325, .036), .016, a)) < .006; s2 = V[:, 2] < .046; s2 &= (V[:, 1] < -.27) & (V[:, 0] > .1); b = np.abs(boots(V)) < .006
        hl = ((V - HIPL) @ (KL - HIPL)) / ((KL - HIPL) @ (KL - HIPL)); hr = ((V - HIPR) @ (KR - HIPR)) / ((KR - HIPR) @ (KR - HIPR)); red = ((np.abs(hl - .52) < .055) & (V[:, 2] > .40) & (V[:, 0] > .03)) | ((np.abs(hr - .52) < .055) & (V[:, 0] < -.03) & (V[:, 2] < .46) & (V[:, 1] < .22))
        return paint(V, (red, RED), (b, (.74, .74, .74)), (s1 | s2, GREY))
    SL = [(HIPR, KR, (-1, 0, 0), .135, (.12, .40, .64, .88)), (HIPL, KL, (1, 0, 0), .135, (.12, .40, .64, .88)), (KR, (-.17, .34, .155), (-1, 0, 0), .108, (.30, .92)), (KL, (.19, -.375, .20), (1, 0, 0), .108, (.30, .92))]
    lg = sdf("suit legs", legs, (-.38, -.68, -.02), (.38, .60, .82), .0058, c, cl, zl, fold=.022, calm=lambda P: .12 + .88 * ss(.0, .03, boots(P)), sew=SL, dust=lambda V: .95 * (1 - ss(.02, .46, V[:, 2])) + 1.0 * np.exp(-(np.linalg.norm(V - KR, axis=1) / .20) ** 2) + .80 * np.exp(-(np.linalg.norm(V - KL - [0, -.05, 0], axis=1) / .15) ** 2) + .22 * ss(.1, .5, fbm(V, 5, 3, 77))); lg.parent = root
    EL, WL = np.array([.40, -.27, .80]), np.array([.275, -.44, .735])
    def torso(P):
        d = cap(P, (0, .035, .70), (0, -.115, 1.02), .205, .215, (.006, .11), 6, (.80, 1, 1)); d = su(d, cap(P, SHR + [.07, 0, 0], SHL - [.07, 0, 0], .135, .135), .10); d = su(d, cap(P, SHL - [.05, 0, 0], EL, .118, .096, (.015, .075), 7), .05); d = su(d, cap(P, EL, WL, .098, .074, (.012, .066), 8), .02)
        d = su(d, cap(P, SHR + [.05, 0, 0], SHR, .118, .112), .04); d = np.minimum(d, bx(P, (0, -.31, .93), (.27, .10, .17), .025, rx(np.radians(22)))); return d
    def pack(P):
        a = rx(np.radians(20)); q = bx(P, (0, .205, .985), (.56, .24, .66), .055, a); q = np.minimum(q, bx(P, np.array([0, .205, .985]) + a @ [0, .03, .37], (.46, .20, .16), .045, a)); g = P @ a; return q + .006 * np.exp(-((((g[:, 2] - .12) % .22) - .11) / .006) ** 2)
    def hand(P, W, F, U, curl):
        """glove: palm and fingers from wrist W along F, back of the hand towards U"""
        F = F / np.linalg.norm(F); U = U - F * (U @ F); U /= np.linalg.norm(U); T = np.cross(U, F); d = su(cap(P, W - F * .035, W + F * .02, .062, .055), bx(P, W + F * .075, (.10, .092, .050), .022, np.stack([F, T, U], 1)), .03)
        for i, o_ in enumerate((-.036, -.012, .012, .036)):
            a = W + F * .115 + T * o_; k = curl[i]; f1 = F * np.cos(k) - U * np.sin(k); f2 = F * np.cos(1.9 * k) - U * np.sin(1.9 * k); l = .046 if i in (1, 2) else .040; b = a + f1 * l; e = b + f2 * l * .95; d = su(d, np.minimum(cap(P, a, b, .0165, .0155), cap(P, b, e, .0155, .0145)), .010)
        a = W + F * .045 - T * .040; b = a + (F * .55 - T * .62 - U * .30) * .062; return su(d, np.minimum(cap(P, a, b, .021, .0185), cap(P, b, b + (F * .9 - T * .05 - U * .35) * .042, .0185, .0165)), .016)
    FL = np.array([-.32, -.80, -.36]); UL = np.array([.0, -.35, .93]); al_ = lambda P: np.minimum(torso(P), hand(P, WL + [-.03, -.035, -.02], FL, UL, (.55, .6, .65, .7)))
    def zu(V): g = np.abs(hand(V, WL + [-.03, -.035, -.02], FL, UL, (.55, .6, .65, .7))) < .006; hl = ((V - SHL) @ (EL - SHL)) / ((EL - SHL) @ (EL - SHL)); return paint(V, ((np.abs(hl - .58) < .06) & (V[:, 0] > .24) & (V[:, 2] > .72), RED), (g, (.60, .62, .66)), (np.abs(bx(V, (0, -.31, .93), (.27, .10, .17), .025, rx(np.radians(22)))) < .004, (.80, .80, .78)))
    dU = lambda V: .40 * (1 - ss(.65, 1.0, V[:, 2])) + .95 * np.exp(-(np.linalg.norm(V - WL - [-.05, -.1, -.05], axis=1) / .16) ** 2) + .10 + .42 * np.exp(-((V[:, 0] / .19) ** 2 + ((V[:, 2] - .84) / .13) ** 2)) * (V[:, 1] < .0) + .26 * ss(.1, .5, fbm(V, 6, 3, 78))
    SU_ = [((0, .035, .70), (0, -.115, 1.02), (1, 0, 0), .19, (.10,)), (SHL - [.05, 0, 0], EL, (.2, .3, 1), .107, (.14, .40, .76)), (EL, WL, (.3, .3, 1), .086, (.08, .60)), (SHR + [.05, 0, 0], SHR + [-.02, 0, 0], (0, 0, 1), .115, (.45,))]; bxf = lambda P: bx(P, (0, -.31, .93), (.27, .10, .17), .025, rx(np.radians(22)))
    ub = sdf("suit upper", al_, (-.44, -.66, .52), (.56, .32, 1.26), .0055, c, cl, zu, dust=dU, fold=.021, seed=20, sew=SU_, calm=lambda P: ss(.0, .03, bxf(P)) * (.15 + .85 * ss(.0, .03, hand(P, WL + [-.03, -.035, -.02], FL, UL, (.55, .6, .65, .7))))); pk = sdf("life pack", pack, (-.34, -.10, .52), (.34, .56, 1.44), .0070, c, cl, dust=lambda V: .12 + .55 * (1 - ss(.58, .95, V[:, 2])) + .2 * ss(.1, .5, fbm(V, 5, 3, 79)), fine=.0018, fold=.006, seed=40)
    parts = [ub, pk]
    # hoses, neck ring, chest box knobs, seams
    ex = []; A = np.array
    for sx in (-1, 1): ex.append(tube("hose", curve([A([sx * .12, -.345, .885]), A([sx * .165, -.355, .82]), A([sx * .225, -.24, .79]), A([sx * .245, -.04, .81]), A([sx * .24, .13, .88])], 60) * S, .015 * S * (1 + .10 * (np.arange(len(curve([A([0, 0, 0.0]), A([1, 0, 0]), A([2, 0, 0]), A([3, 0, 0]), A([4, 0, 0])], 60))) % 2)), c, rub if sx > 0 else pbr("hose blue", (.09, .12, .18), .55), 12))
    ex.append(tube("hose", curve([A([.05, -.36, .90]), A([.10, -.42, .95]), A([.13, -.33, 1.08]), A([.10, -.27, 1.17])], 40) * S, .009 * S, c, rub, 8))
    ex.append(lathe("neck ring", [(r_ * S, z_ * S) for r_, z_ in [(.150, -.03), (.170, -.028), (.176, -.012), (.168, -.004), (.176, .006), (.170, .020), (.150, .022)]], c, al, NECK * S, rx(np.radians(14)), 72))
    a = rx(np.radians(22)); Fz = A([0, -.31, .93])
    for i, x_ in enumerate((-.095, -.05, .0, .05, .095)): ex.append(lathe("knob", [(0, .0), (.016 * S, 0), (.016 * S, .014 * S), (.012 * S, .019 * S), (0, .019 * S)][::-1], c, al if i % 2 else rub, (Fz + a @ [x_, -.05, .045]) * S, a @ rx(np.radians(90)), 20))
    ex.append(box("display", A([.13, .010, .040]) * S, c, pbr("display", (.02, .025, .03), .15), (Fz + a @ [-.03, -.051, -.02]) * S, a)); pm = rz(np.radians(20)) @ rx(np.radians(78)); pp = A([.128, -.322, 1.09]); ex += [lathe("patch", [(0, .008 * S), (.030 * S, .008 * S), (.030 * S, 0)][::-1], c, pbr("patch blue", (.03, .07, .17), .85), pp * S, pm, 36), lathe("patch", [(.030 * S, .009 * S), (.0365 * S, .009 * S), (.0365 * S, -.004 * S)][::-1], c, pbr("patch rim", (.72, .70, .64), .85), pp * S, pm, 36), lathe("patch", [(0, .011 * S), (.0125 * S, .0105 * S), (.0125 * S, .006 * S)][::-1], c, bpy.data.materials["patch rim"], (pp + pm @ [.006, .004, 0]) * S, pm, 24)]
    for k_ in range(3): ex.append(rod("strap", (A([-.20 + .20 * k_, .33, 1.27]) + [0, 0, 0]) * S, A([-.20 + .20 * k_, .43, .72]) * S * [1, 1, 1], .008 * S, c, rub, 6)) if k_ != 1 else None
    ex.append(rod("antenna", A([.20, .16, 1.36]) * S, A([.215, .20, 1.66]) * S, .0045 * S, c, al, 6)); parts.append(join("suit fittings", [e for e in ex if e], c))
    for o in parts: o.data.transform(Matrix.Translation((-WAIST * S).tolist())); o.parent = up
    # head
    hd = bpy.data.objects.new("astronaut head", None); c.objects.link(hd); hd.parent = up; hd.location = (NECK - WAIST) * S; hd.rotation_mode = "XYZ"; O = A([0, -.015, .165]); Vc = O + [0, -.040, .0]
    def helm(P):
        d = ell(P, O, (.182, .190, .185)); vis = ell(P, Vc, VR + .012); op = ell(P, O + [0, -.19, -.005], (.142, .17, .132)); d = np.maximum(d, -vis); d = np.maximum(d, -op); d = np.minimum(d, np.maximum(np.maximum(np.abs(ell(P, O, (.186, .194, .189))) - .011, op - .016), -op))
        for sx in (-1, 1): d = np.minimum(d, bx(P, O + [sx * .195, -.055, .055], (.055, .13, .085), .020)); 
        d = np.minimum(d, bx(P, O + [0, -.03, .195], (.085, .13, .050), .018)); return np.minimum(d, cap(P, (0, 0, -.02), (0, 0, .04), .150, .160))
    he = sdf("helmet", helm, (-.27, -.25, -.06), (.27, .24, .44), .0042, c, cl, lambda V: paint(V), fine=.0008, dust=lambda V: .04 + .25 * (1 - ss(-.02, .09, V[:, 2]))); he.parent = hd
    vi = ball("visor", 1, hd.users_collection[0], visor_mat(), 96, 64); v = verts(vi) * VR * S; vi.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); vi.data.update(); vi.location = Vc * S; vi.parent = hd; hx = []
    for sx in (-1, 1):
        for dz in (.018, -.018): hx.append(lathe("lens", [(0, .004 * S), (.010 * S, .004 * S), (.0155 * S, .008 * S), (.0165 * S, 0)], c, al, (O + [sx * .195, -.119, .055 + dz]) * S, rx(np.radians(90)), 20))
    hx.append(lathe("camera", [(0, .006 * S), (.013 * S, .006 * S), (.016 * S, .014 * S), (.018 * S, 0)], c, rub, (O + [0, -.094, .195]) * S, rx(np.radians(90)), 24)); hj = join("helmet fittings", hx, c); hj.parent = hd
    # right arm: pieces along x
    ua = sdf("upper arm", lambda P: cap(P, (0, 0, 0), (L1, 0, 0), .114, .094, (.015, .072), 11), (-.16, -.16, -.16), (L1 + .14, .16, .16), .0055, c, cl, lambda V: paint(V, (np.abs(V[:, 0] - .20) < .02, RED)), dust=lambda V: .12 + .30 * ss(.2, .4, V[:, 0]) + .2 * ss(.1, .5, fbm(V, 6, 3, 80)), fold=.019, seed=60, sew=[((0, 0, 0), (L1, 0, 0), (0, .5, 1), .104, (.10, .42, .78))])
    fa = sdf("forearm", lambda P: np.minimum(cap(P, (0, 0, 0), (L2 - .05, 0, 0), .096, .073, (.012, .062), 12), cap(P, (L2 - .055, 0, 0), (L2 - .025, 0, 0), .070, .070)), (-.14, -.14, -.14), (L2 + .09, .14, .14), .0052, c, cl, lambda V: paint(V, (np.abs(V[:, 0] - L2 + .03) < .016, GREY)), dust=lambda V: .22 + .75 * ss(.08, .30, V[:, 0]) + .15 * ss(.1, .5, fbm(V, 6, 3, 81)), fold=.016, seed=80, sew=[((0, 0, 0), (L2 - .05, 0, 0), (0, .5, 1), .085, (.12, .55))])
    gl = sdf("glove", lambda P: hand(P, A([0, 0, 0.0]), A([1.0, 0, 0]), A([0, 0, 1.0]), (.95, .85, .75, .10)[::-1]), (-.12, -.12, -.14), (.24, .12, .10), .0032, c, cl, lambda V: paint(V, (V[:, 0] > .185, (.30, .34, .42)), (V[:, 0] <= .185, (.62, .64, .67))), fine=.0014, dust=lambda V: .55 + .55 * ss(.03, .17, V[:, 0]))
    for o in (ua, fa, gl): o.parent = root; o.rotation_mode = "QUATERNION"
    # movement ---------------------------------------------------------------------------------------------
    D = np.radians; key(up, "rotation_euler", [(22.0, D(-1)), (23.9, D(0.0)), (25.15, D(4.5)), (25.45, D(4.0)), (26.4, D(-5.0)), (28.6, D(-6.8))], 0); key(up, "rotation_euler", [(22.0, D(0)), (25.15, D(-5)), (26.4, D(9.0)), (28.6, D(11))], 2)
    key(hd, "rotation_euler", [(22.0, D(17)), (24.2, D(20)), (25.2, D(25)), (25.40, D(24)), (26.08, D(-18)), (28.8, D(-25))], 0); key(hd, "rotation_euler", [(22.0, D(-20)), (24.2, D(-24)), (25.2, D(-30)), (25.40, D(-28)), (26.08, D(34)), (28.8, D(38))], 2)
    key(up, "location", [(t_, (WAIST[2] + .0035 * np.sin((t_ - 22) * 2 * np.pi / 3.6)) * S) for t_ in np.arange(21.5, 29.6, .45)], 2)      # breath
    star_moves(hd, Vc - 0)
    s = bpy.context.scene; P0, P3 = A([-.33, -.40, .755]), A([-.345, -.43, .70]); Fp = A([-.30, -.62, -.72]); Fp /= np.linalg.norm(Fp); TIP = A([.2065, -.036, -.0125])
    def arm(f, w):
        """shoulder, elbow, wrist and the three rotations for a wanted wrist place"""
        s.frame_set(f); M = np.array(Matrix.LocRotScale(up.location, up.rotation_euler, None)); sh = (M[:3, :3] @ ((SHR - WAIST) * S) + M[:3, 3]) / S; v = w - sh; dl = min(np.linalg.norm(v), L1 + L2 - .004); v /= np.linalg.norm(v); w = sh + v * dl
        ca = (L1 ** 2 + dl ** 2 - L2 ** 2) / (2 * L1 * dl); pole = A([-.75, .40, -.25]); pole = pole - v * (pole @ v); pole /= np.linalg.norm(pole); e = sh + v * L1 * ca + pole * L1 * np.sqrt(max(0, 1 - ca * ca)); fwd = (w - e) / np.linalg.norm(w - e); g = fwd * .55 + Fp * .8; return sh, e, w, bone(sh, e, pole), bone(e, w, pole), bone(w, w + g, A([-.25, -.55, .75]))
    press = SWITCH + A([0, 0, .029]) - Fp * .208
    for _ in range(25): q_ = arm(1518, press); press = press + .7 * (SWITCH + A([0, 0, .0275]) - q_[2] - q_[5] @ TIP)
    q_ = arm(1518, press); print("finger tip off the button by", ((q_[2] + q_[5] @ TIP - SWITCH - A([0, 0, .0275])) * S * 1000).round(2), "mm")
    KT = [(21.0, P0), (24.1, P0 + [0, 0, .006]), (24.75, press + [.01, .015, .075]), (25.16, press + [0, 0, .018]), (25.30, press), (25.46, press + [0, 0, .004]), (25.95, press + [.03, .04, .10]), (27.0, P3), (29.5, P3 + [.01, .02, .015])]
    tt = np.array([k_[0] for k_ in KT]); PP = np.stack([k_[1] for k_ in KT]); last = [None] * 3; dense = np.arange(20.5, 30.2, 1 / 240); W_ = np.stack([np.interp(dense, tt, PP[:, i]) for i in range(3)], 1); kw = np.exp(-.5 * (np.arange(-72, 73) / 240 / .085) ** 2); kw /= kw.sum(); W_ = np.stack([np.convolve(np.pad(W_[:, i], 72, mode="edge"), kw, "valid") for i in range(3)], 1)
    W_ += (press - np.array([np.interp(25.30, dense, W_[:, i]) for i in range(3)]))[None] * np.exp(-.5 * ((dense - 25.30) / .11) ** 2)[:, None]
    for f in range(int(21.6 * 60), int(29.4 * 60), 3):
        sh, e, w, r1, r2, r3 = arm(f, np.array([np.interp(f / 60, dense, W_[:, i]) for i in range(3)]))
        for i, (o, p_, R_) in enumerate(((ua, sh, r1), (fa, e, r2), (gl, w, r3))):
            q = Matrix(R_.tolist()).to_quaternion()
            if last[i] and last[i].dot(q) < 0: q.negate()
            last[i] = q.copy(); o.location = p_ * S; o.rotation_quaternion = q; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    print("suit", round(time.time() - t0, 1), "s", flush=True); return root
