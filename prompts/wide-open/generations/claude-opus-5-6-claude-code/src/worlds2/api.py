"""Worlds 4 to 7 for the flower and the flight (interface: worlds/NOTES.md).
  h = build(n, q)            n = 4..7, q "rough" or "final" -> dict(col, path, exit, gates, views, W)
  animate(h, n, f0, f1)      keys for film frames f0 to f1. May be called again for other stretches.
  load(q, which)             several at once -> {n: h}
Everything that sways, flies or ripples follows the scene's frame number by itself; animate() keys the gates and the greeters."""
import importlib, os, sys
sys.path[:0] = [p for p in (os.path.dirname(os.path.abspath(__file__)),) if p not in sys.path]
import kit, things, beings, crowd, cloudsea, w4, w5, w6, w7        # all at once, so that a run never mixes older and newer files when somebody syncs meanwhile


def build(n, q="final"):
    return importlib.import_module(f"w{n}").build(q)


def gold():
    """The gold behind the last gate, as a place of its own (collection worlds2_8, middle at 0, we look along +y)."""
    from kit import World, golden
    W = World(8, "gold", (0, 20), (1, .5, .12), (1, .6, .2), 0.0, eye=0.0); W.dome(golden); return dict(col=W.c, path=[(0, 0, 0), (0, 41, 0)], exit=(0, 0, 0), gates=[], views=[], W=W, animate=lambda a, b: None)


def load(q="final", which=(4, 5, 6, 7)):
    return {n: build(n, q) for n in which}


def animate(h, n, f0, f1):
    importlib.import_module(f"w{n}").animate(h, f0, f1)


def veil(cam=None, first=2944.0, last=2980.0, seen=80.0, shift=None):
    """For the part that comes after world 7: the same liquid gold, hung on its camera. It is everything until film frame `first`, then it parts like two lids along the white-hot heart: a thin slit, an almond, a wide eye,
    always wider than high, until its corners have left the picture (after about three quarters of the time to `last`; it starts and ends softly). The gold is pushed up and down with the lids, a fine fringe of threads hangs on their rim like lashes.
    One call after the camera exists; it needs no keys and is gone (scale 0) after `last`.
    shift = frames between the clock of the flight and the clock of the part this hangs in, added to the pattern of the gold (not to first and last). Left out: 280 for the first use (the flight's 3223 is frame 2943 of `eye`), 0 for every later one
    (the room at 3516 goes on from the gold of eye/lastgold.py, which counts the same frames).
    seen = how wide (degrees) the camera of the flight sees at its last frame (worlds/scene.py, hfov): the gold is drawn at that size whatever lens cam has, so that nothing jumps at the join.
      import parts; parts.get("worlds2").veil(cam)
    The shape can be tried without a card: worlds2/lidtest.py."""
    import math
    import bpy
    import numpy as np
    from kit import G, golden, mesh
    import eyes, wkit
    cam = cam or bpy.context.scene.camera; m = bpy.data.materials.new("worlds2_veil"); nt = m.node_tree; nt.nodes.clear(); g = G(nt); shift = (280 if first < 3222 else 0) if shift is None else shift; g.shift = shift; D = .25; p = g.own() * (1 / D); T = g.time()
    v = g.n("ShaderNodeValue"); dr = v.n.outputs[0].driver_add("default_value").driver; x = dr.variables.new(); x.name = "lens"; x.targets[0].id_type = "CAMERA"; x.targets[0].id = cam.data; x.targets[0].data_path = "lens"; dr.expression = "lens / 18"
    X, Y = p.x * v[0], p.y * v[0]                            # -1 to 1 over the width of the picture, whatever the lens
    k = g.clamp((T * 60.0 - (first + shift)) / (last - first)); s = k * k * (3.0 - 2.0 * k); W = s * 1.84 + .0001; H = W * (.16 + .40 * g.step(0.0, .55, k)); q = X / W; lid = H * (1.0 - q * q); slope = H * 2.0 * g.abs(X) / (W * W); far = (g.abs(Y) - lid) / g.m("SQRT", slope * slope + 1.0)          # distance from the rim, outside positive
    # the gold itself, moved apart by the lids
    push = g.max(lid, 0.0); y = g.max(g.abs(Y) - push * g.exp(g.max(g.abs(Y) - push, 0.0) / -.45), 0.0) * g.m("SIGN", Y); w = math.tan(math.radians(seen / 2)); d = g.unit(g.xyz(X * w, 1.0, y * w))
    L = eyes.life((2942.5 + shift) / 60); R = wkit.pose((0, 0, 0), L["yaw"], L["pitch"], L["roll"]).to_3x3(); d = g.xyz(*(g.dot(d, tuple(R[i])) for i in range(3))); c = golden(g, d)          # the sway of the head at the join stays in it
    # threads along the rim
    ang = g.m("ARCTAN2", Y, X); lr = g.m("LOGARITHM", g.length(g.xyz(X, Y, 0.0)) + .02, math.e); thread = lambda f, z, o: g.noise(g.xyz(g.cos(ang) * f, g.sin(ang) * f, lr * z - T * 3.0 + o), 1.0, 1, .5); th = thread(44.0, 5.0, 0.0) * .6 + thread(105.0, 7.0, 9.0) * .4
    size = g.m("SQRT", g.min(W, 1.0)); far = far + (th - .5) * .11 * size * g.step(0.0, .12, k); soft = size * .020 + .004; a = g.clamp(far / (soft * 2.0) + .5); a = a * a * (3.0 - 2.0 * a); rim = g.exp((g.max(far, 0.0) / (size * .03 + .006)) ** 2.0 * -1.0) * g.step(.38, .68, th) * g.step(0.0, .08, k)
    c = c + g.scale(g.xyz(1.0, .50, .01), rim * g.step(.15, .60, k, 1.1, .30)); sh = g.blend(g.clear(), g.glow(c), g.max(a, g.step(.004, 0.0, k)))
    g.n("ShaderNodeOutputMaterial", {"Surface": sh}); m.cycles.emission_sampling = "NONE"; w = D * 1.6; o = mesh("worlds2_veil", np.array([(-w, -w, 0), (w, -w, 0), (w, w, 0), (-w, w, 0)], float), np.array([[0, 1, 2, 3]]), m)
    if not o.users_collection:
        bpy.context.scene.collection.objects.link(o)
    o.parent = cam; o.location = (0, 0, -D); o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = o.visible_volume_scatter = False
    for i in range(3):
        o.driver_add("scale", i).driver.expression = f"1 if frame < {last + 1} else 0"
    return o
