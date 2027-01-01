"""fc30_hair.py: brows, stubble, vellus: hairs that ride on the moving skin (root = fixed mix of the kit's points)"""
import bpy, numpy as np
from fc30_nodes import *
_G = None
def moving_group():
    """geometry nodes: place at scene frame f = straight line between the attributes p0, p1, p2"""
    global _G
    try:
        if _G and _G.name: return _G
    except ReferenceError: pass
    g = bpy.data.node_groups.new("fc30_moving", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = g.nodes.new; K = g.links.new; i, o = N("NodeGroupInput"), N("NodeGroupOutput"); f = N("GeometryNodeInputSceneTime").outputs["Frame"]; at = []
    for k in range(3): a = N("GeometryNodeInputNamedAttribute"); a.data_type = "FLOAT_VECTOR"; a.inputs["Name"].default_value = "p%d" % k; at.append(a.outputs["Attribute"])
    def mx(fa, a, b): q = N("ShaderNodeMix"); q.data_type = "VECTOR"; q.clamp_factor = True; K(fa, q.inputs[0]); K(a, q.inputs[4]); K(b, q.inputs[5]); return q.outputs[1]
    m1 = mx(f, at[0], at[1]); s = N("ShaderNodeMath"); s.operation = "SUBTRACT"; s.inputs[1].default_value = 1; K(f, s.inputs[0]); m2 = mx(s.outputs[0], m1, at[2]); p = N("GeometryNodeSetPosition"); K(i.outputs[0], p.inputs[0]); K(m2, p.inputs["Position"]); K(p.outputs[0], o.inputs[0]); _G = g; return g
def hair_material(name, mel, red, rough=.32, rc=.4, tint=(1, 1, 1)):
    m = bpy.data.materials.new(name); t = NT(m); b = t.n("BsdfHairPrincipled"); b.parametrization = "MELANIN"
    for a, v in (("Melanin", mel), ("Melanin Redness", red), ("Roughness", rough), ("Radial Roughness", .4), ("Coat", .1), ("IOR", 1.55), ("Random Color", rc), ("Random Roughness", .1), ("Tint", (*tint, 1)), ("Offset", .035)):
        if a in b.inputs: b.inputs[a].default_value = v
    t.l(t.n("HairInfo").outputs["Random"], b.inputs["Random"]); t.l(b.outputs[0], t.out.inputs[0]); return m
class Hair:
    def __init__(b, s, name, D, m, taper=.25):
        b.d, b.i, b.p, b.l = D[name + "_d"], D["ix"][D[name + "_i"]], D[name + "_p"][:-1], D[name + "_l"]; r = D[name + "_r"]; n, k = b.l.shape[:2]; b.n = n;
        if name + "_s" in D: k = int(D[name + "_s"]); n //= k          # every point of the strand hangs on its own place of the skin
        P = b.place(s.v); c = bpy.data.hair_curves.new("fc30_%s_%s" % (s.who, name)); c.add_curves([k] * n); c.attributes["position"].data.foreach_set("vector", P.ravel()); u = np.linspace(0, 1, k); rr = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); rr.data.foreach_set("value", (r[:, None] * (1 - (1 - taper) * u ** 2)[None]).astype(np.float32).ravel()); c.materials.append(m)
        for j in range(3): c.attributes.new("p%d" % j, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P.ravel())
        b.o = bpy.data.objects.new(c.name, c); s.col.objects.link(b.o); b.o.parent = s.root; q = b.o.modifiers.new("M", "NODES"); q.node_group = moving_group()
    def place(b, v):
        A = np.add.reduceat(v[b.i] * b.d[:, None], b.p, axis=0); n = b.n; c, e1, e2 = A[:n], A[n:2 * n], A[2 * n:]; N = np.cross(e1, e2); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; t1 = e1 / (np.linalg.norm(e1, axis=1)[:, None] + 1e-12); t2 = np.cross(N, t1); l = b.l; return (c[:, None] + l[..., :1] * t1[:, None] + l[..., 1:2] * t2[:, None] + l[..., 2:] * N[:, None]).astype(np.float32)
    def pose(b, j, p): b.o.data.attributes["p%d" % j].data.foreach_set("vector", b.place(p).ravel()); b.o.data.update_tag()
def lumps(n, K):
    """faces of n little domes: a middle point and three rings of K"""
    q = []; r = lambda j, i: 1 + j * K + i % K
    for i in range(K): q.append([0, r(0, i), r(0, i + 1), -1])
    for j in (0, 1):
        for i in range(K): q.append([r(j, i), r(j + 1, i), r(j + 1, i + 1), r(j, i + 1)])
    q = np.array(q); m = 1 + 3 * K; a = q[None] + (np.arange(n) * m)[:, None, None] * (q[None] >= 0); a = np.where(q[None] < 0, -1, a).reshape(-1, 4); lt = (a >= 0).sum(1); return lt, a[a >= 0]
def mud_material(name):
    """thrown mud: dried spots pale and dull, fresh ones dark and wet"""
    m, t = mat(name, Roughness=.8, IOR=1.4); M = t.math; r = t.attr("rest", True); w = t.attr("wet"); n = t.noise(r, 900., 4., .6); n2 = t.noise(r, 260., 3., .6); c = t.mix(w, (.43, .355, .27), (.088, .063, .042)); c = t.mix(t.ramp(n, .35, .70, 0., .55), c, (.62, .58, .52), "MULTIPLY"); c = t.mix(t.ramp(n2, .5, .75, 0., .4), c, (1.25, 1.2, 1.12), "MULTIPLY"); t.l(c, t.b.inputs["Base Color"]); t.l(t.ramp(w, .45, .95, .92, .20), t.b.inputs["Roughness"]); t.l(t.bump(M("ADD", M("MULTIPLY", n, .0004), M("MULTIPLY", n2, .0005)), 1.), t.b.inputs["Normal"]); return m
class Mud(Hair):
    def __init__(b, s, D):
        b.d, b.i, b.p, b.l = D["mud_d"], D["ix"][D["mud_i"]], D["mud_p"][:-1], D["mud_l"]; b.n, m = b.l.shape[:2]; P = b.place(s.v).reshape(-1, 3); lt, lv = lumps(b.n, (m - 1) // 3); me = mesh("fc30_%s_mud" % s.who, P, lt, lv); fattr(me, "rest", P); fattr(me, "wet", np.repeat(D["mud_w"], m)); mt = mud_material("fc30_%s_mud" % s.who); me.materials.append(mt); b.o = bpy.data.objects.new(me.name, me); s.col.objects.link(b.o); b.o.parent = s.root; threekeys(b.o)
        G = D["gmud_v"]; lt, lv = lumps(len(G), (G.shape[1] - 1) // 3); me = mesh("fc30_%s_mudglass" % s.who, G.reshape(-1, 3), lt, lv); fattr(me, "rest", G.reshape(-1, 3)); fattr(me, "wet", np.repeat(D["gmud_w"], G.shape[1])); me.materials.append(mt); o = bpy.data.objects.new(me.name, me); s.col.objects.link(o); o.parent = s.root
    def pose(b, j, p): setkey(b.o, j, b.place(p).reshape(-1, 3))
def build(s):
    D = {k: v for k, v in np.load(L + "fc30_%s_hair.npz" % s.who).items()}; w = s.who == "woman"; s.hairs.append(Hair(s, "brow", D, hair_material("fc30_%s_brow" % s.who, .42 if w else .82, .3 if w else .35)))
    if not w: s.hairs.append(Hair(s, "beard", D, hair_material("fc30_man_beard", .74, .45, .35, .6), .6))
    if not w: s.hairs.append(Hair(s, "beard2", D, hair_material("fc30_man_beard2", .93, .35, .35, .25), .6))
    if "fringe_l" in D: s.hairs.append(Hair(s, "fringe", D, hair_material("fc30_man_fringe", .88, .35, .20, .25), .35))
    if w: s.hairs.append(Hair(s, "temple", D, hair_material("fc30_woman_temple", .17, .34)))
    v = Hair(s, "vellus", D, hair_material("fc30_%s_vellus" % s.who, .10, .3, .4), .2); v.o.visible_shadow = False; s.hairs.append(v)
    if "mud_l" in D: s.hairs.append(Mud(s, D))
