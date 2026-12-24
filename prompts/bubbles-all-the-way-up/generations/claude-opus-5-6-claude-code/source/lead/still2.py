"""The planet that isn't. b light lead/still2.py -- tag WxH spp [key=value ...]
d=4.5 (distance of the lens from the skin in mm)  ex=3.2 (stops)  storm=w1  front=.12 back=.95 turn=0,0 (how the weather lies on the skin)  aim=-.10,.02  lens=35 roll=-5  out=look/lead/s2_<tag>.jpg"""
import bpy, sys, time; bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, "./lead")
from soap import *
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; tag = a[0]; W, H = map(int, a[1].split("x")); spp = int(a[2]); kw = dict(x.split("=") for x in a[3:]); num = lambda k, d: [float(q) for q in kw.get(k, str(d)).split(",")]
sc = setup(W, H, spp, num("ex", 3.2)[0]); planet, ring, sun = giant(); dark_wall(); sc.cycles.glossy_bounces = 1
ball(name="bubble", pattern=lambda g, p: stormy(g, p, kw.get("storm", "w1"), front=num("front", .12)[0], back=num("back", .95)[0], turn=num("turn", "0,0")))
def cut_ring():
    """the ring's far end behind the planet's night side sticks out as a loose splinter: leave it in the shadow"""
    m = ring.data.materials[0]; g = G(m); o = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); s = o.inputs[0].links[0].from_socket; M = ring.matrix_world.inverted().to_3x3(); far = (M @ PLANET_DIR).normalized(); sh = (M @ SUN_DIR).normalized(); p = g.coord(); k = g.m("MULTIPLY", g.m("GREATER_THAN", g.v("DOT_PRODUCT", p, far), .0), g.m("LESS_THAN", g.v("DOT_PRODUCT", p, sh), -.2)); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], k); g.l.new(s, x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0])
cut_ring(); at = N_HIT * BUBBLE_R + VIEW * num("d", 4.5)[0] * 1e-3
# droplets of soapy water and dust in the air of the dark room: they pass for stars
rng = np.random.default_rng(5); n = 1500; P = np.stack([rng.uniform(-1.6, .9, n), rng.uniform(.25, 2.6, n), rng.uniform(-.8, 1.1, n)], 1).astype(np.float32); r = (rng.lognormal(-9.05, .62, n)).astype(np.float32)
def on_giant(p):
    """does this speck stand in front of the mirrored planet or its ring?"""
    d = (Vector(p) - at).normalized(); b = at.dot(d); c = at.length_squared - BUBBLE_R ** 2; q = b * b - c
    if q <= 0: return False
    for s, sg in ((-b - q ** .5, 1), (-b + q ** .5, -1)):
        h = at + d * s; r_ = mirror(d, h.normalized());
        if r_.angle(PLANET_DIR) < math.radians(16.1): return True
        n_ = ring.matrix_world.to_3x3().col[2].normalized(); den = r_.dot(n_); t_ = (ring.matrix_world.translation - h).dot(n_) / den if abs(den) > 1e-6 else -1; rr = ((h + r_ * t_) - ring.matrix_world.translation).length / PLANET_R
        if t_ > 0 and 1.2 < rr < 2.35: return True
    return False
ok = np.array([not on_giant(p) for p in P]); P, r = P[ok], r[ok]; n = len(P); print("stars", n)
pc = bpy.data.pointclouds.new("dust"); pc.resize(n); pc.attributes["position"].data.foreach_set("vector", P.ravel()); (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", r)
m, g = material("dust"); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=(.9, .88, .84))); pc.materials.append(m); sc.collection.objects.link(bpy.data.objects.new("dust", pc))
e = VIEW.cross(Vector((0, 0, 1))).normalized(); u, v = num("aim", "-.10,.02"); camera(at, at - VIEW + e * u + VIEW.cross(e) * v, num("lens", 35)[0], roll=num("roll", -5)[0]); shoot(kw.get("out", f"look/lead/s2_{tag}.jpg"))
