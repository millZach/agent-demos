"""The end of the rush: the eye of light that opens in the honey is full of the liquid gold of world 7, and by frame 3512 that gold is the whole picture. The room begins in the same gold at 3516.
  inside(tree)   -> colour socket: their gold as a picture that stands still on the camera, for the openings in the wall and for what lies behind it (pour.py)
  build(cam)     -> the very same gold on a plane in front of the camera. It opens like an eye out of the middle, FIRST to LAST. Inside the opening it is the same picture, so nobody sees it come (the wall itself passes us at frame 3510).
Both use worlds2's own `golden` and the numbers of worlds2/api.py veil(): 80 degrees wide, the sway of the head at frame 2942.5, driven by the frame number."""
import math
import numpy as np
import bpy

SEEN, FIRST, LAST = 80.0, 3500.0, 3512.0


def _picture(g, x, y):
    """x, y: -1 to 1 over the width of the picture (y is smaller by the shape of the picture)."""
    import eyes, wkit
    from kit import golden
    L = eyes.life(2942.5 / 60); R = wkit.pose((0, 0, 0), L["yaw"], L["pitch"], L["roll"]).to_3x3(); w = math.tan(math.radians(SEEN / 2)); d = g.unit(g.xyz(x * w, 1.0, y * w)); return golden(g, g.xyz(*(g.dot(d, tuple(R[i])) for i in range(3))))


def inside(tree):
    import parts
    with parts.inside("worlds2"):
        from kit import G
        g = G(tree); r = bpy.context.scene.render; p = g.n("ShaderNodeTexCoord")["Window"]; return _picture(g, (p.x - .5) * 2.0, (p.y - .5) * (2.0 * r.resolution_y / r.resolution_x)).k


def build(cam):
    import parts
    with parts.inside("worlds2"):
        from kit import G, mesh
        m = bpy.data.materials.new("eye_lastgold"); nt = m.node_tree; nt.nodes.clear(); g = G(nt); D = .06; p = g.own() * (1 / D); T = g.time()
        v = g.n("ShaderNodeValue"); dr = v.n.outputs[0].driver_add("default_value").driver; x = dr.variables.new(); x.name = "lens"; x.targets[0].id_type = "CAMERA"; x.targets[0].id = cam.data; x.targets[0].data_path = "lens"; dr.expression = "lens / 18"
        c = _picture(g, p.x * v[0], p.y * v[0]); X, Y = p.x * v[0], p.y * v[0]; k = g.clamp((T * 60.0 - FIRST) / (LAST - FIRST)); k = k * k * (1.35 - .35 * k); W, H = k * 2.6 + .002, k * 2.1 + .0008; ang = g.m("ARCTAN2", Y, X); r = g.length(g.xyz(X, Y, 0.0))
        torn = g.noise(g.xyz(g.cos(ang) * 2.2, g.sin(ang) * 2.2, g.m("LOGARITHM", r + .02, 2.718) * .8 - T * 1.6), 1.5, 2, .45) - .5; e = g.m("SQRT", (X / W) ** 2.0 + .0001) ** 2.0 + g.abs(Y) / H + torn * .22
        a = g.max(g.step(1.0, .55, e) * g.step(0.0, .03, k), g.step(.36, .49, k)); g.n("ShaderNodeOutputMaterial", {"Surface": g.blend(g.clear(), g.glow(c), a)}); m.cycles.emission_sampling = "NONE"
        w = D * 1.6; o = mesh("eye_lastgold", np.array([(-w, -w, 0), (w, -w, 0), (w, w, 0), (-w, w, 0)], float), np.array([[0, 1, 2, 3]]), m)
    if not o.users_collection:
        bpy.context.scene.collection.objects.link(o)
    o.parent = cam; o.location = (0, 0, -D); o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = o.visible_volume_scatter = False
    for i in range(3):
        o.driver_add("scale", i).driver.expression = f"1 if frame > {FIRST - 1} else 0"
    return o
