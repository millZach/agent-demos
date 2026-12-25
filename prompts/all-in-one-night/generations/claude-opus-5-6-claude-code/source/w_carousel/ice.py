"""the lake: mirror from above, deep clear ice from below, cracks, bubbles, lights, a slow fish"""
from land import *; from folk import put, person, spline
RT = float(np.sqrt(RI ** 2 - ICE ** 2))
def top(c):
    n = N("i lake"); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=7, Detail=8, Roughness=.6).outputs[0]; f = n("TexNoise", None, Vector=ob, Scale=190, Detail=5, Roughness=.7).outputs[0]
    wp = n("VectorMath", dict(operation="ADD"), i0=ob, i1=n("VectorMath", dict(operation="SCALE"), i0=n("TexNoise", None, Vector=ob, Scale=9, Detail=4).outputs["Color"], Scale=.16)).outputs[0]
    v1 = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=wp, Scale=5.2).outputs[0]; v2 = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=wp, Scale=17).outputs[0]; k1 = n.ramp(v1, [(0, 1.0), (.012, .35), (.05, 0.0)]); k2 = n.math("MULTIPLY", n.ramp(v2, [(0, 1.0), (.018, 0.0)]), n.ramp(a, [(.42, 0.0), (.6, .7)])); cr = n.math("MAXIMUM", k1, k2)
    dust = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", a, .75), n.math("MULTIPLY", f, .30)), [(.565, 0.0), (.66, 1.0)]), .75)
    ro = n.math("ADD", .012, n.math("ADD", n.math("MULTIPLY", n.ramp(a, [(.42, 0.0), (.60, 1.0)]), .07), n.math("MULTIPLY", dust, .4))); bp = n("Bump", None, Height=n.math("ADD", n.math("MULTIPLY", a, .5), n.math("ADD", n.math("MULTIPLY", f, .010), n.math("MULTIPLY", cr, -.02))), Strength=.10, Distance=.006).outputs[0]
    gl = n("BsdfGlossy", None, Color=(.66, .64, .74), Roughness=ro, Normal=bp); dk = n("AddShader", None, i0=n("BsdfDiffuse", None, Color=(.012, .016, .035)), i1=n("Emission", None, Color=(.006, .004, .018), Strength=1.0)); wh = n("BsdfDiffuse", None, Color=(.62, .66, .78)); s = n("MixShader", None, Fac=.86, i1=dk, i2=gl); s = n("MixShader", None, Fac=n.math("MAXIMUM", dust, n.math("MULTIPLY", cr, .55)), i1=s, i2=wh); m = n.out(s)
    nr = 40; na = 256; r = np.linspace(0.002, RT, nr); a_ = np.linspace(0, TAU_, na + 1); X = np.stack([np.outer(r, np.cos(a_)), np.outer(r, np.sin(a_)), np.full((nr, na + 1), ICE)], -1); g = G(); g.grid(X, 0, flip=True); o = g.obj("lake top", c, [m], 1.0); return o
def lines(c, C, U):
    """skate traces, and the two runner lines"""
    r = np.random.default_rng(5); g = G()
    def strip(P, w, m=0, up=.0004): P = np.asarray(P, float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; s = np.stack([-t[:, 1], t[:, 0]], 1) * np.broadcast_to(w, len(P))[:, None]; X = np.stack([np.c_[P - s, np.full(len(P), ICE + up)], np.c_[P + s, np.full(len(P), ICE + up)]]); g.grid(X, m, flip=True)
    for i in range(130):
        q = 6.8 + r.normal(0, .36); a = r.uniform(0, TAU_); l = r.uniform(.15, .55); t = np.linspace(0, 1, 26); rr = q + r.uniform(-.5, .5) * np.sin(t * np.pi * r.choice([1, 2])); P = np.stack([C[0] + rr * U * np.cos(a + l * t), C[1] + rr * U * np.sin(a + l * t)], -1); k = np.hypot(*P.T) < RT - .02; (strip(P, .00055 * np.sin(np.pi * t) ** .5) if k.all() else None)
    # clue: sleigh runners, 1.15 m apart, begin and end on clean ice
    t = np.linspace(0, 1, 120); mid = np.stack([-.375 + .215 * t + .02 * np.sin(np.pi * t), -.255 - .345 * t], -1); return g, strip, mid
def deep(c):
    """what lies against the glass below the lake: clear dark ice, denser with depth, white fractures"""
    n = N("i glass side"); ob = n("TexCoord").outputs["Object"]; z = n("SeparateXYZ", None, Vector=ob).outputs[2]; d = n.math("DIVIDE", n.math("SUBTRACT", ICE, z), .57); a = n("TexNoise", None, Vector=ob, Scale=5, Detail=8, Roughness=.62).outputs[0]
    wp = n("VectorMath", dict(operation="ADD"), i0=ob, i1=n("VectorMath", dict(operation="SCALE"), i0=n("TexNoise", None, Vector=ob, Scale=6, Detail=6).outputs["Color"], Scale=.22)).outputs[0]; v = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=wp, Scale=3.6).outputs[0]; v2 = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=wp, Scale=13).outputs[0]
    k = n.math("MULTIPLY", n.math("ADD", n.ramp(v, [(0, .9), (.004, .30), (.016, .05), (.05, 0.0)]), n.math("MULTIPLY", n.ramp(v2, [(0, .7), (.02, 0.0)]), n.ramp(a, [(.52, 0.0), (.68, 1.0)]))), n.ramp(a, [(.44, .04), (.62, .9)])); rim = n.ramp(n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .05)), [(0, .85), (.012, .55), (.035, .10), (.10, 0.0)])
    cl = n.ramp(d, [(0, (.56, .53, .68)), (.35, (.36, .34, .52)), (1.0, (.12, .12, .26))]); t = n("BsdfTransparent", None, Color=cl); w = n("AddShader", None, i0=n("BsdfDiffuse", None, Color=(.50, .56, .66)), i1=n("BsdfTranslucent", None, Color=(.20, .21, .27)))
    m = n.out(n("AddShader", None, i0=n("MixShader", None, Fac=n.math("MULTIPLY", n.math("MAXIMUM", n.math("MULTIPLY", k, .50), rim), .62, True), i1=t, i2=w), i1=n("Emission", None, Color=n.ramp(d, [(0, (.020, .010, .055)), (1, (.004, .006, .022))]), Strength=.5)))
    th = np.linspace(np.arccos(ICE / RI), np.pi - .002, 70); a_ = np.linspace(0, TAU_, 257); X = np.stack([RI * np.outer(np.sin(th), np.cos(a_)), RI * np.outer(np.sin(th), np.sin(a_)), RI * np.outer(np.cos(th), 0 * a_ + 1)], -1); g = G(); g.grid(X, 0); o = g.obj("deep ice", c, [m], 1.0); o.visible_shadow = False; return o
def cracks(c):
    """fracture sheets hanging from the lake into the ice, at every depth: a torn white upper edge, a pale veil below, feather lines along the break"""
    r = np.random.default_rng(23); g = G(); UV = []; n = N("i fracture"); at = n("SeparateXYZ", None, Vector=n("Attribute", dict(attribute_name="uvw")).outputs["Vector"]); u_, v_, sd = at.outputs; ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=13, Detail=9, Roughness=.66).outputs[0]
    fe = n("TexNoise", None, Vector=n("CombineXYZ", None, X=n.math("ADD", n.math("MULTIPLY", u_, 34), n.math("MULTIPLY", v_, 9)), Y=n.math("MULTIPLY", v_, 2.2), Z=sd), Scale=1.0, Detail=6, Roughness=.68).outputs[0]; veil = n.math("MULTIPLY", n.ramp(fe, [(.34, 0.0), (.86, 1.0)]), n.ramp(a, [(.36, 0.0), (.62, 1.0)])); down = n.ramp(v_, [(0, .8), (.05, .42), (.45, .26), (.85, 0.0)]); rimm = n.math("ADD", n.ramp(v_, [(0, .9), (.035, 0.0)]), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ADD", v_, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .5)), .82)), [(0, .28), (.03, 0.0)]), 1.0)); al = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", veil, down), rimm), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", u_), [(.24, 1.0), (.48, 0.0)]), .80), True)
    w = n("AddShader", None, i0=n("BsdfDiffuse", None, Color=(.62, .66, .76)), i1=n("AddShader", None, i0=n("BsdfTranslucent", None, Color=(.30, .32, .40)), i1=n("Emission", None, Color=(.24, .24, .40), Strength=1.0))); m = n.out(n("MixShader", None, Fac=al, i1=n("BsdfTransparent"), i2=w))
    # (angle, distance, heading, length, depth): big ones first, clear of the middle of the mirror image
    L_ = [(-128, .66, -32, .60, .36), (-52, .66, 36, .56, .34), (-160, .66, -66, .46, .30), (-22, .66, 66, .44, .28), (-100, .69, -8, .46, .20), (-76, .69, 16, .40, .17), (-140, .62, -58, .30, .22), (-38, .62, 58, .30, .20)] + [(r.uniform(-195, 15), r.uniform(.60, .70), r.uniform(0, 180), r.uniform(.10, .24), r.uniform(.05, .16)) for _ in range(12)]
    for q, (an, d, hd, L, H) in enumerate(L_):
        an, h = np.radians(an), np.radians(hd); p = np.array([d * np.cos(an), d * np.sin(an)]); nu, nv = 80, 34; u = np.linspace(-.5, .5, nu); v = np.linspace(0, 1, nv)[:, None]; wv = vn(np.stack([u * L * 6, 0 * u + q, 0 * u], -1), 1.0, q, 4) * .07; dx, dy = np.cos(h), np.sin(h); dep = H * (1 - (2 * np.abs(u)) ** 2.4) * (.80 + .45 * vn(np.stack([u * 5, 0 * u + q, 0 * u], -1), 1, q + 5, 4)); of = wv + .16 * v ** 1.5 * np.sin(q * 1.7 + .6) + .02 * np.sin(u * 9 + v * 4 + q) * v; x = p[0] + dx * u * L - dy * of; y = p[1] + dy * u * L + dx * of; z = ICE - .001 - np.clip(dep, .002, None) * v; X = soft(np.stack([x + 0 * v, y + 0 * v, z], -1), .90, .778); g.grid(X, 0); UV.append(np.stack([np.broadcast_to(u, z.shape), np.broadcast_to(v, z.shape), 0 * z + q * 3.7], -1).reshape(-1, 3))
    o = g.obj("fractures", c, [m], 1.0); o.data.attributes.new("uvw", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(UV).astype(np.float32).ravel()); o.visible_shadow = False; return o
def bubbles(c):
    """gas frozen on its way up: stacks of flat pearls"""
    r = np.random.default_rng(31); src = coll("i bubble kind", bpy.context.scene.collection); n = N("i bubble"); lw = n("LayerWeight", None, Blend=.5).outputs["Facing"]; e = n.ramp(lw, [(.15, .10), (.60, .45), (.95, 1.0)]); m = n.out(n("MixShader", None, Fac=e, i1=n("BsdfTransparent", None, Color=(.86, .86, .95)), i2=n("AddShader", None, i0=n("BsdfGlossy", None, Color=(.8, .8, .95), Roughness=.12), i1=n("Emission", None, Color=(.42, .40, .85), Strength=.14)))); g = G(); g.ell((0, 0, 0), (1, 1, .42), 0, None, 20, 10); g.obj("bubble", src, [m], 1.0); P, Z = [], []
    for q in range(64):
        a = r.uniform(np.radians(-205), np.radians(25)); d = r.uniform(.46, .72); x, y = d * np.cos(a), d * np.sin(a); z = ICE - .012; s0 = r.uniform(.005, .021); n_ = r.integers(7, 30)
        for i in range(n_):
            s = s0 * r.uniform(.22, 1.2) * (1 - .5 * i / n_); z -= s * r.uniform(.9, 2.4) + .002; p = np.array([x + r.normal(0, .0045), y + r.normal(0, .0045), z])
            if np.linalg.norm(p) < .765 - s: P.append(p); Z.append(s)
    for q in range(2600):
        p = r.normal(0, 1, 3); p *= r.uniform(.35, .76) / np.linalg.norm(p); p[2] = -abs(p[2])
        if p[2] < ICE - .02 and p[1] < .2: P.append(p); Z.append(r.uniform(.0008, .0026))
    k = len(P); o = instancer("bubbles", np.array(P), Rx(r.normal(0, .1, k)), np.array(Z), np.zeros(k, int), src, c); o.visible_shadow = False; return o
def fish(c):
    """an old pike, long as a boat, under the lake; swims with a wave along the body"""
    from animals import Vol, eye; v = Vol((-1.35, -.35, -.40), (1.2, .35, .42), .012); C = (.10, .13, .10); v.col = C
    S_ = [(-1.0, .035, .055), (-.85, .040, .075), (-.6, .075, .12), (-.3, .115, .165), (.1, .13, .18), (.45, .115, .155), (.68, .095, .115), (.85, .080, .070), (1.0, .062, .040), (1.10, .045, .026)]
    for (a, w, h), (b, w2, h2) in zip(S_[:-1], S_[1:]): v.cap((a, 0, 0), (b, 0, -.01), w, w2, .05, (1, 1, h / w))
    fin = lambda P, R, sc: v.chain(P, R, .01, col=(.22, .09, .05), sc=sc)
    fin([(-1.0, 0, .02), (-1.15, 0, .17), (-1.30, 0, .30)], [.06, .06, .02], (1, .25, 1)); fin([(-1.0, 0, -.02), (-1.15, 0, -.15), (-1.28, 0, -.26)], [.06, .06, .02], (1, .25, 1)); fin([(-.55, 0, .10), (-.68, 0, .24), (-.80, 0, .30)], [.09, .08, .02], (1, .2, 1)); fin([(-.52, 0, -.10), (-.66, 0, -.22), (-.78, 0, -.27)], [.09, .07, .02], (1, .2, 1))
    for y in (1, -1): fin([(.42, y * .09, -.10), (.30, y * .19, -.18), (.20, y * .25, -.22)], [.05, .05, .02], (1, .4, .4)); fin([(-.12, y * .07, -.15), (-.22, y * .13, -.24)], [.045, .02], (1, .4, .5))
    eye(v, (.80, .072, .050), .018); X, Y, Z = v.grid(); v.paint(lambda x, y, z: (np.sin(x * 26 + 3 * np.sin(z * 22)) * np.sin(z * 34 + 2 * np.sin(x * 9)) - .45) * -.02, (.42, .44, .26), .015); v.paint(lambda x, y, z: np.maximum(np.maximum(z + .09, -.19 - z), -.55 - x), (.55, .55, .46), .05)
    n = N("i fish"); at = n("Attribute", dict(attribute_name="paint")).outputs["Color"]; m = n.out(n("BsdfPrincipled", None, Base_Color=at, Roughness=.28, Metallic=.25, Emission_Color=at, Emission_Strength=.12)); s = .112; o = put(v, "old pike", c, m, s); q = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", q); q = q.reshape(-1, 3); x = q[:, 0] / s; A = .015 + .085 * np.clip(.7 - x, 0, 2) ** 1.5 * .5; o.shape_key_add(name="Basis"); T = 2.3
    for nm, fn in (("cos", np.cos), ("sin", np.sin)):
        w = q.copy(); w[:, 1] += s * A * (np.sin(x * 2.6) if nm == "cos" else np.cos(x * 2.6)); k = o.shape_key_add(name=nm); k.slider_min = -1; k.data.foreach_set("co", w.ravel())
        for t in np.arange(30, 38, T / 12): k.value = float(fn(2 * np.pi * t / T)); k.keyframe_insert("value", frame=t * FPS)
    from carousel import fc_linear
    for t in np.arange(30, 60.1, .25): u = (t - 34.2) * .058; o.location = (-.28 + u, -.47 - .25 * u, -.505 + .012 * np.sin(t * .8)); o.rotation_euler = (0, .03 * np.sin(t * .8 + 1), -.25); o.keyframe_insert("location", frame=t * FPS); o.keyframe_insert("rotation_euler", frame=t * FPS)
    fc_linear(o); return o
def sunk(c):
    """a few old lanterns that went through the ice in other winters and still glow, deep down, each with its own faint halo"""
    r = np.random.default_rng(2); g = G(); m = [pbr("i drowned iron", (.03, .03, .035), .5, .6)]; ho = G(); hm = []
    for i, (x, y, z, col, e, s_) in enumerate(((.47, -.30, -.455, (1.0, .42, .12), 1.5, .062), (.26, -.33, -.605, (.20, .85, .50), .8, .050), (.56, .05, -.400, (.80, .20, .75), 1.0, .050), (-.50, .06, -.50, (1.0, .42, .12), .9, .055))):
        R = Rz(np.array(r.uniform(0, 6))) @ Rx(np.array(r.uniform(-.7, .7))) @ Ry(np.array(r.uniform(-.6, .6))); p = np.array([x, y, z]); f = lambda q: R @ (np.asarray(q, float) * s_) + p; n = N(f"i drowned light {i}"); nz = n("TexNoise", None, Vector=n("TexCoord").outputs["Object"], Scale=70, Detail=4).outputs[0]; m.append(n.out(n("Emission", None, Color=col, Strength=n.math("MULTIPLY", n.ramp(nz, [(.3, .15), (.7, 1.6)]), e)))); g.box(f((0, 0, .11)), np.array([.105, .105, .15]) * s_ , 1 + i, R, .1 * s_ * .2)
        for q in (0, .20): g.box(f((0, 0, q)), np.array([.17, .17, .04]) * s_, 0, R, .008 * s_)
        for a_ in (-1, 1):
            for b_ in (-1, 1): g.box(f((a_ * .06, b_ * .06, .10)), np.array([.018, .018, .20]) * s_, 0, R, .004 * s_)
        t = np.linspace(0, np.pi, 9); g.tube([f((.05 * np.cos(q), 0, .23 + .07 * np.sin(q))) for q in t], .010 * s_, 0, 5); ho.ell(f((0, 0, .10)), (.048,) * 3, i, None, 32, 20); n = N(f"i halo {i}"); lw = n("LayerWeight", None, Blend=.5).outputs["Facing"]; hm.append(n.out(n("AddShader", None, i0=n("BsdfTransparent"), i1=n("Emission", None, Color=col, Strength=n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1.0, lw), 3.5), .055 * e)))))
    o = ho.obj("halos", c, hm, 1.0); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return g.obj("sunken lanterns", c, m, 1.0)
