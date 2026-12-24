"""The floating ball of soapy water she dips the wire into, with its clump of suds, alive. suds(st) takes the place of suds() in room/place.py; life(st) calls it by itself when no living ball is there yet.

Water without weight: waves with 2, 3, 4 and 5 lumps round the ball, each kind with the time real water needs at this size, sqrt(l(l-1)(l+2) s / rho R^3): 1.86, .96, .62 and .44 s. Every wave is a zonal harmonic round its own axis.
One field of waves (a function of the direction seen from the middle) moves the skin of the ball AND everything that sits on it, so the suds ride along and can neither tear off nor sink in. The direction of the skin is worked out with it, exactly.
The suds are a lighter copy of the ones in still 3 (cabin/cap.sh: same bubbles, 2.5 instead of 8.3 million points)."""
import sys, os, math
import numpy as np
import foam
from foam import *
from mathutils import Quaternion
TAU = 2 * math.pi; REST = 23.6
C0, BR = Vector((-.132, .022, -.050)), .037
CAP = Vector((.10, -.72, .68)).normalized().to_track_quat("-Y", "Z")                          # how the clump sits on the ball
PERIOD = {l: TAU / math.sqrt(l * (l - 1) * (l + 2) * .0728 / (1000 * BR ** 3)) for l in (2, 3, 4, 5)}
AMP, AXES = {2: .0116, 3: .0081, 4: .0041, 5: .0017}, {2: 5, 3: 5, 4: 4, 5: 3}                # in radii
WINDOW = (21.2, 28.0)                                                                          # it moves only while it can be seen
P_ = {2: lambda x: 1.5 * x ** 2 - .5, 3: lambda x: x * (2.5 * x ** 2 - 1.5), 4: lambda x: (35 * x ** 4 - 30 * x ** 2 + 3) / 8, 5: lambda x: x * (63 * x ** 4 - 70 * x ** 2 + 15) / 8}
D_ = {2: lambda x: 3 * x, 3: lambda x: 7.5 * x ** 2 - 1.5, 4: lambda x: x * (17.5 * x ** 2 - 7.5), 5: lambda x: (315 * x ** 4 - 210 * x ** 2 + 15) / 8}

def terms():
    """[(l, axis, signal of time)]: the axes of one kind lie far from each other, no signal is a plain sine"""
    g = np.random.default_rng(23); out = []
    for l, n in AXES.items():
        best, D = -1, None
        for _ in range(300):
            q = g.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); c = 1 - np.abs(q @ q.T - 2 * np.eye(n)).max() if l % 2 == 0 else 1 - (q @ q.T - 2 * np.eye(n)).max()
            if c > best: best, D = c, q
        for d in D:
            w = TAU / PERIOD[l] * (1 + g.normal(0, .03)); w2 = w * (1 + g.choice([-1, 1]) * g.uniform(.07, .15)); p, p2 = g.uniform(0, TAU, 2); a = AMP[l] * g.uniform(.7, 1.3)
            out.append((l, d, lambda t, a=a, w=w, w2=w2, p=p, p2=p2: a * (.70 * np.sin(w * t + p) + .42 * np.sin(w2 * t + p2))))
    return out

def field(n, t, T=None):
    """numpy twin of the nodes: directions n (k, 3) -> how far out (in radii), slope along the ball"""
    f, G = np.zeros(len(n)), np.zeros_like(n)
    for l, d, s in T or terms(): x = n @ d; a = s(t); f += a * P_[l](x); G += (a * D_[l](x))[:, None] * d
    return f, G - n * (G * n).sum(1)[:, None]

def clip(fn, w, e=.5):
    """fn inside the window w, standing still outside, starting and stopping softly (as in life.py)"""
    def at(t):
        t = min(max(t, w[0]), w[1]); u, v = t - w[0], w[1] - t
        return fn(w[0] + e / 2 + u * u / (2 * e) if u < e else (w[1] - e / 2 - v * v / (2 * e) if v < e else t))
    return at
def drive(st, tree, fn, w):
    """a number that follows fn while the window is open, and stands still before and after"""
    if st.t1 > w[0] and st.t0 < w[1]: return st.value(tree, clip(fn, w))
    n = tree.nodes.new("ShaderNodeValue"); n.outputs[0].default_value = clip(fn, w)(st.t0); return n.outputs[0]

def waves(st):
    ng = bpy.data.node_groups.new("waves on water", "GeometryNodeTree")
    for n, io, ty in (("n", "INPUT", "NodeSocketVector"), ("f", "OUTPUT", "NodeSocketFloat"), ("slope", "OUTPUT", "NodeSocketVector")): ng.interface.new_socket(n, in_out=io, socket_type=ty)
    g = G(ng); n = g.add("NodeGroupInput").outputs[0]; f = S = None
    for l, d, s in terms():
        a = drive(st, ng, s, WINDOW); x = g.v("DOT_PRODUCT", n, tuple(d)); q = g.m("MULTIPLY", x, x)
        if l == 2: p, k = g.m("MULTIPLY_ADD", q, 1.5, -.5), g.m("MULTIPLY", x, 3.)
        if l == 3: p, k = g.m("MULTIPLY", x, g.m("MULTIPLY_ADD", q, 2.5, -1.5)), g.m("MULTIPLY_ADD", q, 7.5, -1.5)
        if l == 4: p, k = g.m("MULTIPLY_ADD", q, g.m("MULTIPLY_ADD", q, 4.375, -3.75), .375), g.m("MULTIPLY", x, g.m("MULTIPLY_ADD", q, 17.5, -7.5))
        if l == 5: p, k = g.m("MULTIPLY", x, g.m("MULTIPLY_ADD", q, g.m("MULTIPLY_ADD", q, 7.875, -8.75), 1.875)), g.m("MULTIPLY_ADD", q, g.m("MULTIPLY_ADD", q, 39.375, -26.25), 1.875)
        p = g.m("MULTIPLY", a, p); k = g.v("SCALE", tuple(d), scale=g.m("MULTIPLY", a, k)); f = p if f is None else g.m("ADD", f, p); S = k if S is None else g.v("ADD", S, k)
    S = g.v("SUBTRACT", S, g.v("SCALE", n, scale=g.v("DOT_PRODUCT", S, n))); o = g.add("NodeGroupOutput"); g.l.new(f, o.inputs[0]); g.l.new(S, o.inputs[1]); return ng

def ride(o, ng, mid, q, normals=False):
    """o swims with the waves. mid = the ball's middle in o's own space, q = turns o's directions into the ball's"""
    t = bpy.data.node_groups.new("ride " + o.name, "GeometryNodeTree"); [t.interface.new_socket("g", in_out=k, socket_type="NodeSocketGeometry") for k in ("INPUT", "OUTPUT")]; g = G(t); i, out = g.add("NodeGroupInput"), g.add("NodeGroupOutput"); ax, an = q.to_axis_angle()
    def rot(v, s): x = g.add("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE"); g.put(x.inputs["Vector"], v); g.put(x.inputs["Axis"], tuple(ax)); g.put(x.inputs["Angle"], an * s); return x.outputs[0]
    p = g.v("SUBTRACT", g.add("GeometryNodeInputPosition").outputs[0], tuple(mid)); n = g.v("NORMALIZE", p); w = g.add("GeometryNodeGroup"); w.node_tree = ng; g.l.new(rot(n, 1) if an else n, w.inputs[0]); f = w.outputs[0]; geo = i.outputs[0]
    if normals:                                                                                  # the exact directions stored with the water turn with the skin
        a = g.add("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR"); a.inputs["Name"].default_value = "wn"; N = a.outputs["Attribute"]; k = g.m("DIVIDE", g.v("DOT_PRODUCT", N, n), g.m("ADD", 1., f)); N = g.v("NORMALIZE", g.v("SUBTRACT", N, g.v("SCALE", rot(w.outputs[1], -1) if an else w.outputs[1], scale=k)))
        s = g.add("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT"); s.inputs["Name"].default_value = "wn"; g.l.new(geo, s.inputs["Geometry"]); g.l.new(N, s.inputs["Value"]); geo = s.outputs[0]
    s = g.add("GeometryNodeSetPosition"); g.l.new(geo, s.inputs["Geometry"]); g.l.new(g.v("SCALE", p, scale=f), s.inputs["Offset"]); g.l.new(s.outputs[0], out.inputs[0]); o.modifiers.new("waves", "NODES").node_group = t

def anchor(o):
    """patterns made from object coordinates would crawl over a surface that bends: give them the place where each point rests"""
    me = o.data; n = len(me.vertices); c = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", c); (me.attributes.get("rest") or me.attributes.new("rest", "FLOAT_VECTOR", "POINT")).data.foreach_set("vector", c)
    for k, m in enumerate(me.materials):
        if not m or not any(x.type == "TEX_COORD" and x.outputs["Object"].is_linked for x in m.node_tree.nodes): continue
        m = m.copy(); me.materials[k] = m; t = m.node_tree; a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "rest"
        for x in list(t.nodes):
            if x.type == "TEX_COORD":
                for l in list(x.outputs["Object"].links): t.links.new(a.outputs["Vector"], l.to_socket)

def clump():
    """the suds: ready made from out/cabin/suds.blend (cabin/cap.sh), a second instead of ten. -> walls, water"""
    f = f"{ROOT}/out/cabin/suds.blend"
    if os.path.exists(f):
        with bpy.data.libraries.load(f, link=False) as (_, q): q.objects = ["suds film", "suds water"]
        for o in q.objects: bpy.context.scene.collection.objects.link(o)
        return q.objects
    old = foam.ROOT; foam.ROOT = f"{ROOT}/out/cabin"
    try: _, a, b = foam.soap_foam("cap", 4)
    finally: foam.ROOT = old
    anchor(a); a.name, b.name = "suds film", "suds water"; return a, b

DRIFT = Vector((-.0007, .0001, -.0002)); SPIN, RATE = Vector((.35, .30, .88)).normalized(), math.radians(1.7)
def suds(st):
    """the ball, its clump of suds and their slow drift"""
    for o in list(bpy.data.objects):                                                             # the still ones, if room/place.py has made them
        if o.type == "MESH" and (o.name.startswith("water ball") or o.data.attributes.get("inw") or o.data.attributes.get("wn")) and (o.matrix_world.translation - C0).length < .1: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    ng = waves(st); m, g = material("soapy water"); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(.93, .97, 1.), Roughness=.0, IOR=1.33, Transmission_Weight=1.))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=8, radius=BR); w = bpy.context.object; w.name = "water ball"; w.data.materials.append(m); w.data.polygons.foreach_set("use_smooth", np.ones(len(w.data.polygons), bool)); ride(w, ng, (0, 0, 0), Quaternion()); w["alive"] = 1
    a, b = clump()
    for o, k in ((a, False), (b, True)): ride(o, ng, (0, .046, 0), CAP, k); o.parent = w; o.matrix_basis = CAP.to_matrix().to_4x4() @ Matrix.Scale(BR / .042, 4) @ Matrix.Translation((0, -.046, 0))
    for o in (w, a, b): o.visible_diffuse = o.visible_shadow = False
    w.rotation_mode = "QUATERNION"; at = clip(lambda t: C0 + DRIFT * (t - REST) + Vector((.0009 * (math.sin(.83 * t + 1.) - math.sin(.83 * REST + 1.)), .0006 * (math.sin(.61 * t) - math.sin(.61 * REST)), .0008 * (math.sin(.71 * t + 2.) - math.sin(.71 * REST + 2.)))), WINDOW); turn = clip(lambda t: Quaternion(SPIN, RATE * (t - REST) + .02 * (math.sin(1.1 * t) - math.sin(1.1 * REST))), WINDOW)
    if st.t1 > WINDOW[0] and st.t0 < WINDOW[1]: st.key(w, "location", at); st.key(w, "rotation_quaternion", turn)
    else: w.location, w.rotation_quaternion = at(st.t0), turn(st.t0)
    return w, a, b
