"""The soap of the web: the walls and the water of still 1, dry and invisible at first, wet where the front has passed (52 to 55.8 s). The grains are drawn by web/splat.py and added by web/join.py.
The camera is moved into the foam's own frame (web/cam.py), so that the cabin, the planet and the foam stand exactly as in still 1."""
import sys, bpy, math, numpy as np
from foam import *                                               # lead/foam.py
import cam, look, stage
from cam import path
PLACE = "foam"; SPP = 96; BOUNCES = 40; KEEP = True
def EXPOSURE(t): return look.exposure(t)

def move_camera(st):
    """from the path's frame into the foam's"""
    o = st.cam; c = o.data; layer = next((a.split("=")[1] for a in sys.argv if a.startswith("layer=")), "all"); last = None
    for f in st.grid:
        t = f / st.fps; M, D, k = cam.foam_camera(t); M = Matrix([list(map(float, r)) for r in M]); q = M.to_quaternion()
        if last and q.dot(last) < 0: q.negate()
        last = q; o.location, o.rotation_quaternion = M.translation, q; c.dof.focus_distance = D; c.dof.aperture_fstop = max(path.lens(t) * 1e-3 / max(cam.aperture(t) * cam.width(t), 1e-12), 1e-6); c.clip_start, c.clip_end = (D if layer == "back" else D * 1e-3), (D if layer == "front" else 1e6)
        for p in ("location", "rotation_quaternion"): o.keyframe_insert(p, frame=f)
        for p in ("clip_start", "clip_end"): c.keyframe_insert(p, frame=f)
        for p in ("focus_distance", "aperture_fstop"): c.dof.keyframe_insert(p, frame=f)

def wetting(st, m, lo, hi, rag=.16):
    """nothing where it is dry, the real material where the front has passed. lo, hi = seconds after its arrival between which it comes"""
    g = G(m); o = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); s = o.inputs[0].links[0].from_socket; now = st.value(m.node_tree, lambda t: t); n, _ = g.noise(g.coord(), 700., 4, .6)
    u = g.m("ADD", g.m("SUBTRACT", now, g.attr("tau")), g.m("MULTIPLY", g.m("SUBTRACT", n, .5), rag)); k = g.m("DIVIDE", g.m("SUBTRACT", u, lo), hi - lo, clamp=True); k = g.m("MULTIPLY", g.m("MULTIPLY", k, k), g.m("SUBTRACT", 3., g.m("MULTIPLY", k, 2.)))
    x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], k); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(s, x.inputs[2]); g.l.new(x.outputs[0], o.inputs[0]); return g, u

def slide(st, m, side, amount=.55):
    """the mirrored planet glides over each wall into its place while the front passes: the wall's direction is tilted at first and comes to rest"""
    g = G(m); now = st.value(m.node_tree, lambda t: t); u = g.m("SUBTRACT", now, g.attr("tau")); k = g.m("DIVIDE", g.m("SUBTRACT", .30, u), .95, clamp=True); k = g.m("MULTIPLY", g.m("MULTIPLY", k, k), amount); n = g.v("NORMALIZE", g.v("ADD", g.add("ShaderNodeNewGeometry").outputs["Normal"], g.v("SCALE", side, scale=k)))
    for b in m.node_tree.nodes:
        if b.type == "BSDF_PRINCIPLED": g.put(b.inputs["Normal"], n)

def build(st, **kw):
    sc = st.scene; sc.cycles.glossy_bounces = int(kw.get("gloss", 24)); sc.cycles.transparent_max_bounces = int(kw.get("clear", 96)); move_camera(st); giant()
    if int(kw.get("cabin", 1)): surroundings(.35, .25)
    else: dark_wall(); room()
    f, film_o, water_o = soap_foam("d", 1, eye=cam.AT, golden=0, dim=(0,)); z = np.load(f"{ROOT}/out/web/tau.npz"); A, B, Q = f["A"].astype(np.int64), f["B"].astype(np.int64), f["Q"]; uk, k = np.unique(A * 100000 + B, return_inverse=True); u = np.unique(Q.astype(np.int64) * len(uk) + k[:, None])
    film_o.data.attributes.new("tau", "FLOAT", "POINT").data.foreach_set("value", z["V"][u // len(uk)]); water_o.data.attributes.new("tau", "FLOAT", "POINT").data.foreach_set("value", z["W"])
    slide(st, film_o.data.materials[0], tuple(float(x) for x in look.SLIDE)); wetting(st, film_o.data.materials[0], -.50, -.10); wetting(st, water_o.data.materials[0], -.20, .15)
    far = lambda t: (path.distance("foam", t) + .40) / cam.scale(t); c = behind(st.cam, 1.3); L0, F0 = st.cam.data.lens, .46; c.parent = st.cam; c.matrix_parent_inverse = Matrix.Identity(4); c.rotation_mode = "XYZ"; c.rotation_euler = (0, 0, 0)                # the black card: as in foam/place.py
    st.key(c, "location", lambda t: (0, 0, -far(t))); st.key(c, "scale", lambda t: (L0 / path.lens(t) * far(t) / F0,) * 2 + (1.,))
    m = c.data.materials[0]; g = G(m); r = next(n for n in m.node_tree.nodes if n.type == "MIX_SHADER"); s = r.inputs[0].links[0].from_socket; g.put(r.inputs[0], g.m("MULTIPLY", s, st.value(m.node_tree, lambda t: float(look.S(t, 53., 55.)))))
