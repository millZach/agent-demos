"""strands: scalp hair, brows, stubble (ride on the skin), ponytail (follows the stored swing)"""
import bpy, os, numpy as np
import hd30 as _h
def hair_material(name, mel, red, rough=.28, rr=.12, rc=.35, tint=(1, 1, 1), tone=False):
    m = bpy.data.materials.new(name); t = _h.NT(m); b = t.n("BsdfHairPrincipled"); b.parametrization = "MELANIN"; S = lambda a, v: b.inputs[a].__setattr__("default_value", v) if a in b.inputs else None
    S("Melanin", mel); S("Melanin Redness", red); S("Roughness", rough); S("Radial Roughness", .38); S("Coat", .12); S("IOR", 1.55); S("Random Color", rc); S("Random Roughness", rr); S("Tint", (*tint, 1)); S("Offset", .035); q = t.n("HairInfo") if hasattr(bpy.types, "ShaderNodeHairInfo") else None
    if q: t.l(q.outputs["Random"], b.inputs["Random"])
    if tone: t.l(t.math("MULTIPLY", t.attr("tone"), mel, clamp=True), b.inputs["Melanin"])
    t.l(b.outputs[0], t.out.inputs[0]); return m
_G = None
def moving_group():
    """geometry nodes: place at scene frame f = straight line between the attributes p0, p1, p2"""
    global _G
    try:
        if _G and _G.name: return _G
    except ReferenceError: pass
    g = bpy.data.node_groups.new("hd30_moving", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = g.nodes.new; L = g.links.new; i, o = N("NodeGroupInput"), N("NodeGroupOutput"); f = N("GeometryNodeInputSceneTime").outputs["Frame"]; at = []
    for k in range(3): a = N("GeometryNodeInputNamedAttribute"); a.data_type = "FLOAT_VECTOR"; a.inputs["Name"].default_value = "p%d" % k; at.append(a.outputs["Attribute"])
    def mx(fa, a, b): q = N("ShaderNodeMix"); q.data_type = "VECTOR"; q.clamp_factor = True; L(fa, q.inputs[0]); L(a, q.inputs[4]); L(b, q.inputs[5]); return q.outputs[1]
    m1 = mx(f, at[0], at[1]); s = N("ShaderNodeMath"); s.operation = "SUBTRACT"; s.inputs[1].default_value = 1; L(f, s.inputs[0]); m2 = mx(s.outputs[0], m1, at[2]); p = N("GeometryNodeSetPosition"); L(i.outputs[0], p.inputs[0]); L(m2, p.inputs["Position"]); L(p.outputs[0], o.inputs[0]); _G = g; return g
def curves(s, name, P, r, m, taper=.55, moving=False, tone=None):
    n, k = P.shape[:2]; c = bpy.data.hair_curves.new("hd30_%s_%s" % (s.who, name)); c.add_curves([k] * n); c.attributes["position"].data.foreach_set("vector", np.asarray(P, np.float32).ravel()); rr = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); u = np.linspace(0, 1, k); rr.data.foreach_set("value", (np.asarray(r)[:, None] * (1 - (1 - taper) * u ** 3)[None]).astype(np.float32).ravel()); c.materials.append(m)
    if tone is not None: tone = np.asarray(tone, np.float32); c.attributes.new("tone", "FLOAT", "POINT" if tone.ndim == 2 else "CURVE").data.foreach_set("value", tone.ravel())
    o = bpy.data.objects.new(c.name, c); s.col.objects.link(o); o.parent = s.root
    if moving:
        for j in range(3): c.attributes.new("p%d" % j, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(P, np.float32).ravel())
        q = o.modifiers.new("M", "NODES"); q.node_group = moving_group()
    return o
class Bound:
    """hairs that ride on moving skin"""
    def __init__(b, s, name, t, q, r, m): b.t, b.q = t, q.astype(np.float32); b.o = curves(s, name, b.place(s.B["skin_v"]), r, m, .3, True)
    def place(b, v):
        A = v[b.t]; e1 = A[:, 1] - A[:, 0]; e1 = e1 / (np.linalg.norm(e1, axis=1)[:, None] + 1e-12); n = np.cross(e1, A[:, 2] - A[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; e2 = np.cross(n, e1); c = (A[:, 0] + A[:, 1] + A[:, 2]) / 3; return c[:, None] + b.q[..., :1] * e1[:, None] + b.q[..., 1:2] * e2[:, None] + b.q[..., 2:] * n[:, None]
    def pose(b, j, v): b.o.data.attributes["p%d" % j].data.foreach_set("vector", b.place(v).astype(np.float32).ravel()); b.o.data.update_tag()
LEN = .45; NODES = 19
GOLD = dict(root=.250, length=.118, wet=.165, red=.20)          # melanin of her hair (0 white .. 1 black) and its share of red
class Pony:
    K = 24
    def __init__(b, s, D, m):
        b.D = D; b.tie = D["tie"].astype(float); f = _h.L + "hd30_woman_pony.npz"; b.S = np.load(f)["p"] if os.path.exists(f) else None; b.u = np.linspace(0, 1, b.K); b.wind = np.load(f)["wind"] if b.S is not None else None; o = D["pony_o"]; b.o1, b.o2 = o[:, :1], o[:, 1:]; b.o = curves(s, "pony", b.place(0), D["pony_r"], m, .5, True, b.tones())
    def tones(b):
        """melanin along the ponytail: honey at the root, light golden lengths with thin lighter strands, only the lowest 6 to 8 cm darker from the wet"""
        D = b.D; m = D["pony_l"][:, None] * b.u[None] * LEN; r = np.random.default_rng(77); n = len(m); t = np.clip(D["pony_tone"], .35, 2.2) ** .62; lt = r.random(n) < .16; t = np.where(lt, t * .50, t); wet = (LEN * .845 + .012 * np.sin(D["pony_c"] * 2.4))[:, None]; return GOLD["length"] * t[:, None] * (1 + (GOLD["root"] / GOLD["length"] - 1) * np.exp(-(m / .055) ** 1.5)) + GOLD["wet"] * np.clip((m - wet) / .035, 0, 1) * t[:, None]
    def centre(b, k):
        if b.S is not None: return b.S[min(max(int(k), 0), len(b.S) - 1)].astype(float), float(b.wind[min(max(int(k), 0), len(b.S) - 1)])
        s = np.linspace(0, LEN, NODES); return b.tie + np.stack([0 * s, -.035 * (1 - np.exp(-s / .05)), -s], 1), 0.
    def place(b, k):
        Q, wind = b.centre(k); n = 140; t = np.linspace(0, NODES - 1, n); i = np.clip(t.astype(int), 0, NODES - 2); f = (t - i)[:, None]; Pm = np.concatenate([[2 * Q[0] - Q[1]], Q, [2 * Q[-1] - Q[-2]]]); a, p, q, d = Pm[i], Pm[i + 1], Pm[i + 2], Pm[i + 3]; C = .5 * (2 * p + (q - a) * f + (2 * a - 5 * p + 4 * q - d) * f ** 2 + (3 * p - a - 3 * q + d) * f ** 3)
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N1 = np.empty_like(T); v = np.array([1., 0, 0]); 
        for z in range(n): v = v - (v @ T[z]) * T[z]; v = v / np.linalg.norm(v); N1[z] = v
        N2 = np.cross(T, N1); D = b.D; s = D["pony_l"][:, None] * b.u[None]; x = s * (n - 1); i = np.minimum(x.astype(int), n - 2); f = (x - i)[..., None].astype(np.float32); g = lambda A: A.astype(np.float32)[i] * (1 - f) + A.astype(np.float32)[i + 1] * f
        m = (s * LEN).astype(np.float32); e = m / np.maximum(D["pony_l"][:, None] * LEN, 1e-3); R = np.interp(m, [0, .012, .05, .13, .26, .38, .46], [.0076, .0088, .0135, .0175, .0165, .0120, .0062]) * (1 + .02 * wind); q = np.interp(m, [0, .015, .06, .2, .45], [.0016, .0018, .0026, .0029, .0027]) * (1 - .55 * e ** 3) * (1 + .15 * wind); am = D["pony_a"][:, None] * .0022 * np.clip(m / .08, 0, 1) * (1 - .25 * wind); w = 6.283 * D["pony_f"][:, None] * m / .160 + D["pony_ph"][:, None]; fl = wind * .0032 * np.clip(m / .3, 0, 1) ** 2 * np.sin(D["pony_ph"][:, None] * 3 + k * .16 * D["pony_f"][:, None] - m * 22); sp = np.clip(m / LEN, 0, 1) ** 2 * (.0095 + .004 * wind); S = D["pony_s"]; E = D["pony_e"]; kp = D["pony_kp"][D["pony_k"]]; kd = D["pony_kd"][D["pony_k"]]; lw = np.clip((m - .02) / .12, 0, 1); l1 = lw * (.0040 * np.sin(m * 21 + kp[:, :1]) + .0014 * np.sin(m * 47 + kp[:, 1:2])) + sp * kd[:, :1] * .9; l2 = lw * (.0040 * np.sin(m * 18 + kp[:, 2:]) + .0014 * np.cos(m * 41 + kp[:, :1])) + sp * kd[:, 1:2] * .9
        return g(C) + g(N1) * (b.o1 * R + E[:, :1] * q + am * np.sin(w) + fl + l1 + sp * S[:, :1])[..., None] + g(N2) * (b.o2 * R + E[:, 1:] * q + am * np.cos(w * .87 + 1.1) + fl * np.cos(D["pony_ph"][:, None]) + l2 + sp * S[:, 1:2])[..., None] + g(T) * (sp * S[:, 2:])[..., None]
    def pose(b, j, k): b.o.data.attributes["p%d" % j].data.foreach_set("vector", b.place(k).astype(np.float32).ravel()); b.o.data.update_tag()
def build(s):
    D = {k: v for k, v in np.load(_h.L + "hd30_%s_hair%s.npz" % (s.who, "" if s.face else "f")).items()}; w = s.who; s.bound = []; s.pony = None
    if w == "woman":
        m = hair_material("hd30_woman_hair", 1., GOLD["red"], .22, tone=True, tint=(1, .42, .20)); curves(s, "scalp", D["scalp_p"], D["scalp_r"], m, tone=np.clip(D["scalp_tone"], .5, 1.6) * GOLD["root"]); curves(s, "loose", D["loose_p"], D["loose_r"], m, .3, tone=np.clip(D["loose_tone"], .5, 2.1) * GOLD["length"] * .85); s.pony = Pony(s, D, m); bm = hair_material("hd30_woman_brow", .36, .12, .35)
        from hd30_gear import plastic, lathe, quads
        a = np.linspace(0, 6.2832, 64, endpoint=False); pr = [(.0084 + .0042 * np.cos(q), .0052 * np.sin(q)) for q in np.linspace(0, 6.2832, 15)]; v, f = lathe(pr, 64); v = v * (1 + .05 * np.sin(np.arctan2(v[:, 0], v[:, 2]) * 9))[:, None]; quads(s, "tie", v + D["tie"] + [0, -.004, 0], f, plastic("hd30_woman_tie", (.02, .06, .075), .8))
    else: m = hair_material("hd30_man_hair", .80, .35, .30); curves(s, "scalp", D["scalp_p"], D["scalp_r"], m, .35); bm = m
    if not s.face: return
    if w == "man": s.bound.append(Bound(s, "beard", D["beard_t"], D["beard_q"], D["beard_r"], hair_material("hd30_man_beard", .72, .45, .4)))
    s.bound.append(Bound(s, "brow", D["brow_t"], D["brow_q"], D["brow_r"], bm))
