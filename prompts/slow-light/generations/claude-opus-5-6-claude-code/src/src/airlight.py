"""The mist and steam of finish/air.py, put into the render itself instead of on top of the finished picture. Then hands and rocks in front of it have clean edges, focus and movement blur it properly, and the pool and river mirror it.
Outside Blender, once per frame:   python src/airlight.py bake out/air/0075.npy --t 2.5 --eye 0 0 2.8
     (a table: for every direction towards the land and for a row of distances, how much light the air has added by there and how much it lets through)
Inside Blender, after everything is loaded:   import airlight; airlight.attach("out/air/0075.npy")   and for the next frame   airlight.show("out/air/0076.npy")
Pictures made this way are finished with  finish.py --no-air."""
import math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
A0, A1, E0, E1, NA, NE, NS, D0, D1 = -1.25, 1.25, -.082, .196, 896, 144, 22, 150.0, 2300.0          # azimuth (radians, 0 = ahead), upward part of the direction, columns, rows, distances
def distances(): return D0 * (D1 / D0) ** (np.arange(NS) / (NS - 1))
def directions(): a, e = np.meshgrid(np.linspace(A0, A1, NA), np.linspace(E0, E1, NE)); c = np.sqrt(1 - e * e); return np.stack([np.sin(a) * c, np.cos(a) * c, e], -1)
def bake(out, eye, t):
    """Rows bottom to top, distances one above the other; three numbers of light and one of what gets through."""
    sys.path[:0] = [str(ROOT / "finish"), str(ROOT / "src"), str(ROOT / "land")]; import air as A
    D, far, eye = directions(), distances(), np.asarray(eye, float); T = np.zeros((NS, NE, NA, 4), "f4"); T[0, ..., 3] = 1
    if hasattr(A, "slices"): q = A.slices(D.reshape(-1, 3), far, eye, t).reshape(NE, NA, NS, -1); T[..., :3] = np.moveaxis(q[..., :3], 2, 0); T[..., 3] = np.moveaxis(q[..., 3:].mean(-1), 2, 0)
    else:
        for i in range(1, NS): P = eye + D * far[i]; b = A.add(np.zeros_like(P), P, eye, t, dirs=D); w = A.add(np.ones_like(P), P, eye, t, dirs=D); T[i, ..., :3] = b; T[i, ..., 3] = (w - b).mean(-1)
    T[..., 0, :, :3] = T[..., -1, :, :3] = 0; T[..., 0, :, 3] = T[..., -1, :, 3] = 1; f = pathlib.Path(out); f.parent.mkdir(parents=True, exist_ok=True); g = f.with_suffix(".tmp.npy"); np.save(g, T.reshape(NS * NE, NA, 4).astype("f2")); g.replace(f); return T

# ---------------------------------------------------------------- inside Blender
def show(f):
    """Puts the table of one frame into every place that uses it."""
    import bpy
    T = np.load(f).astype("f4"); old = bpy.data.images.get("air table"); im = bpy.data.images.new("air table new", NA, NS * NE, alpha=True, float_buffer=True, is_data=True); im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(T.ravel()); im.update()
    for g in [*bpy.data.node_groups, *[w.node_tree for w in bpy.data.worlds if w.node_tree]]:
        for n in g.nodes:
            if n.bl_idname == "ShaderNodeTexImage" and n.get("air"): n.image = im
    if old: bpy.data.images.remove(old)
    im.name = "air table"; return im
def _group():
    """In: Color, From Eye (vector from the eye to the point). Out: Color with the air in front of it."""
    import bpy, slowlight as SL
    if "Air" in bpy.data.node_groups: return bpy.data.node_groups["Air"]
    g = bpy.data.node_groups.new("Air", "ShaderNodeTree"); g.interface.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor"); g.interface.new_socket("From Eye", in_out="INPUT", socket_type="NodeSocketVector"); g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    k = SL.Nodes(g); i, o = k.new("NodeGroupInput").outputs, k.new("NodeGroupOutput"); m, v = k.m, k.v; R = i["From Eye"]; d = m("MAXIMUM", v("LENGTH", R), .001); x, y, z = k.sep(R)
    u = m("DIVIDE", m("SUBTRACT", m("ARCTAN2", x, y), A0), A1 - A0); u = m("DIVIDE", m("ADD", m("MULTIPLY", m("MINIMUM", m("MAXIMUM", u, 0.0), 1.0), NA - 1.0), .5), NA)
    e = m("DIVIDE", m("SUBTRACT", m("DIVIDE", z, d), E0), E1 - E0); e = m("ADD", m("MULTIPLY", m("MINIMUM", m("MAXIMUM", e, 0.0), 1.0), NE - 1.0), .5)
    s = m("MULTIPLY", m("DIVIDE", m("LOGARITHM", m("DIVIDE", d, D0), math.e), math.log(D1 / D0)), NS - 1.0); s = m("MINIMUM", m("MAXIMUM", s, 0.0), NS - 1.001); a = m("FLOOR", s); f = m("SUBTRACT", s, a); q = []
    for j in (0.0, 1.0): n = k.new("ShaderNodeTexImage", extension="EXTEND", interpolation="Linear"); n["air"] = 1; k.put(n.inputs[0], k.xyz(u, m("DIVIDE", m("ADD", e, m("MULTIPLY", m("ADD", a, j), float(NE))), float(NE * NS)))); q.append(n.outputs)
    light = v("ADD", v("SCALE", q[0][0], scale=m("SUBTRACT", 1.0, f)), v("SCALE", q[1][0], scale=f)); through = m("ADD", m("MULTIPLY", q[0][1], m("SUBTRACT", 1.0, f)), m("MULTIPLY", q[1][1], f)); k.put(o.inputs[0], v("ADD", v("SCALE", i["Color"], scale=through), light)); return g
def attach(f):
    """Puts the air in front of everything lit by the SlowLight shader and in front of the sky, for eyes and mirrors only."""
    import bpy, slowlight as SL
    air = _group(); g = bpy.data.node_groups.get("SlowLight")
    if g and not any(n.type == "GROUP" and n.node_tree == air for n in g.nodes):
        k = SL.Nodes(g); k.x = 4000; em = next(n for n in g.nodes if n.type == "EMISSION" and n.outputs[0].is_linked); src = em.inputs[0].links[0].from_socket; eye = next(n for n in g.nodes if n.type == "GROUP_INPUT").outputs["Eye"]; P = k.new("ShaderNodeNewGeometry").outputs["Position"]; n = k.new("ShaderNodeGroup"); n.node_tree = air; k.put(n.inputs[0], src); k.put(n.inputs[1], k.v("SUBTRACT", P, eye)); k.put(em.inputs[0], n.outputs[0])
    nt = bpy.context.scene.world.node_tree
    if not any(n.type == "GROUP" and n.node_tree == air for n in nt.nodes):
        k = SL.Nodes(nt); k.x = 4000; bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); src = bg.inputs[0].links[0].from_socket; D = k.new("ShaderNodeTexCoord").outputs["Generated"]; lp = k.new("ShaderNodeLightPath").outputs; on = k.m("MINIMUM", k.m("ADD", lp["Is Camera Ray"], k.m("ADD", lp["Is Glossy Ray"], lp["Is Singular Ray"])), 1.0); n = k.new("ShaderNodeGroup"); n.node_tree = air; k.put(n.inputs[0], src); k.put(n.inputs[1], k.v("SCALE", D, scale=5000.0)); k.put(bg.inputs[0], k.mix(on, src, n.outputs[0]))
    return show(f)
if __name__ == "__main__":
    import argparse, time
    a = argparse.ArgumentParser(); a.add_argument("what", choices=["bake"]); a.add_argument("out"); a.add_argument("--t", type=float, default=0.0); a.add_argument("--eye", type=float, nargs=3, default=[0, 0, 2.8]); a = a.parse_args(); t0 = time.time(); T = bake(a.out, a.eye, a.t); print(f"air table {T.shape}, thickest {1 - T[..., 3].min():.2f}, brightest {T[..., :3].max():.3f}, {time.time() - t0:.1f} s")
