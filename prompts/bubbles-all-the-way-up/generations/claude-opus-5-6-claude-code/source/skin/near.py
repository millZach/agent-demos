"""The close-up maps of the great storm (out/giant/w0.png, w1.png, w2.png; those that are there) in the giant's shader, for giant_look/look.py. Layout and numbers: giant/FROM_SKIN.md.

    c = near.close(g, q, foot, col, mirror)        q = unit vector in the planet's own axes, foot = width of a pixel in its radii, col = what all.png shows there -> the same clouds with everything finer that the pixel can show
    near.maps()                                    which of the two are there"""
import bpy, math, os, numpy as np
ROOT = os.environ.get("PLANCK", "."); LC, BC = math.radians(32.075), math.radians(5.263)
C = (math.cos(BC) * math.cos(LC), math.cos(BC) * math.sin(LC), math.sin(BC)); E = (-math.sin(LC), math.cos(LC), 0.); N = (-math.sin(BC) * math.cos(LC), -math.sin(BC) * math.sin(LC), math.cos(BC))          # middle, right, up; frame of the map: x = cos B cos L, y = cos B sin L, z = sin B
WIDE = {"w0": 2.0, "n0": 2.0, "w1": 1.0, "w2": .24}; ALL = 2 * math.pi / 16384                                             # width of each picture in radians; width of a pixel of all.png
SHARP = {"w0": 2.6}                                                                                # how many of its pixels one pixel of the film may cover when it comes in (the others: 1.25). 2.6: between 19.0 and 18.5 s, before the globe looks painted
LATE = {"n0": 3}                                                                              # n0 = w0 with the storm as a torn clearing (giant/v2/clear.py), and how many pictures of it there are (n0, n0_1, n0_2, each 4 times coarser). It comes and goes by film time and not by pixels: Giant.fresh() in giant_look/look.py
only = None                                                                                 # look.py: these maps and no others
def pixels(): r = bpy.context.scene.render; return r.resolution_x * r.resolution_percentage / 100 / 2560.          # foot = width of a pixel; the moments must be the same in a small and in a large picture
def maps(folder=None): folder = folder or os.environ.get("NEAR", "out/giant"); return [(k, a, f"{ROOT}/{folder}/{k}.png") for k, a in WIDE.items() if (only is None or k in only) and os.path.exists(f"{ROOT}/{folder}/{k}.png")]
def smooth(g, x, a, b, lo=0., hi=1.):
    n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); g.put(n.inputs["Value"], x)
    for k, v in (("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)): n.inputs[k].default_value = v
    return n.outputs["Result"]
def within(g, r, name, wide, late=None):
    """a picture goes out over its outer tenth; n0 shrinks to the storm itself while we back away (late[1] from 0 to 1), so the globe round it is the accepted one"""
    a = smooth(g, r, .48 * wide, .40 * wide, 0., 1.)
    if name not in LATE or late is None: return a
    b = smooth(g, r, .34, .20, 0., 1.); return g.m("ADD", a, g.m("MULTIPLY", late[1], g.m("SUBTRACT", b, a)))
def close(g, q, foot, col, mirror=False, folder=None, srgb=True, sharp=1.25, still=None, late=None):
    """every picture comes in when the pixel gets finer than the picture before it can show (sharp = how many of its pixels one screen pixel may still cover), and goes out over its outer tenth. still = the same place before the wind has moved it: the whirl in the eye must lie exactly on the one in the field, so no wind carries it"""
    p = g.v("MULTIPLY", q, (1., -1. if mirror else 1., 1.)); k = g.m("DIVIDE", 2., g.m("ADD", 1.0001, g.v("DOT_PRODUCT", p, C))); a, b = g.m("MULTIPLY", g.v("DOT_PRODUCT", p, E), k), g.m("MULTIPLY", g.v("DOT_PRODUCT", p, N), k); r = g.m("MAXIMUM", g.m("ABSOLUTE", a), g.m("ABSOLUTE", b)); front = g.m("GREATER_THAN", g.v("DOT_PRODUCT", p, C), 0.); last = ALL
    for name, wide, file in maps(folder):
        i = bpy.data.images.load(file, check_existing=True); i.colorspace_settings.name = "sRGB" if srgb else "Non-Color"; px = wide / i.size[0]
        if name in LATE:
            if late is None: continue
            uv = g.xyz(g.m("MULTIPLY_ADD", a, 1 / wide, .5), g.m("MULTIPLY_ADD", b, 1 / wide, .5), 0.); lod = g.m("MINIMUM", g.m("MAXIMUM", g.m("LOGARITHM", g.m("DIVIDE", foot, 1.7 * px), 4.), 0.), float(LATE[name] - 1)); c = None
            for k_ in range(LATE[name]):
                j = i if not k_ else bpy.data.images.load(file[:-4] + f"_{k_}.png", check_existing=True); j.colorspace_settings.name = i.colorspace_settings.name; t = g.add("ShaderNodeTexImage", image=j, interpolation="Cubic", extension="EXTEND"); g.put(t.inputs[0], uv); x = g.v("SCALE", t.outputs[0], scale=g.m("MAXIMUM", g.m("SUBTRACT", 1., g.m("ABSOLUTE", g.m("SUBTRACT", lod, float(k_)))), 0.)); c = x if c is None else g.v("ADD", c, x)
            col = g.mix(g.m("MULTIPLY", front, g.m("MULTIPLY", late[0], within(g, r, name, wide, late))), col, c); continue
        if px >= last: continue                                                                      # no finer than what is there already
        t = g.add("ShaderNodeTexImage", image=i, interpolation="Cubic", extension="EXTEND"); g.put(t.inputs[0], g.xyz(g.m("MULTIPLY_ADD", a, 1 / wide, .5), g.m("MULTIPLY_ADD", b, 1 / wide, .5), 0.))
        k_ = SHARP.get(name, sharp); lg = g.m("LOGARITHM", g.m("MULTIPLY", foot, pixels()), 10.); on = smooth(g, lg, math.log10(last * k_), math.log10(max(px * k_, last * k_ / 3.2)), 0., 1.); inside = smooth(g, r, .48 * wide, .40 * wide, 0., 1.); w = g.m("MULTIPLY", front, g.m("MULTIPLY", on, inside)); col = g.mix(w, col, t.outputs[0]); last = px
    if still is not None: p = g.v("MULTIPLY", still, (1., -1. if mirror else 1., 1.)); k = g.m("DIVIDE", 2., g.m("ADD", 1.0001, g.v("DOT_PRODUCT", p, C))); a, b = g.m("MULTIPLY", g.v("DOT_PRODUCT", p, E), k), g.m("MULTIPLY", g.v("DOT_PRODUCT", p, N), k)
    return _whirl().lay(g, a, b, foot, col, float(WHIRL)) if srgb and WHIRL != "none" and only is None else col
WHIRL = os.environ.get("WHIRL", "1")                                                                 # none: without it, 0: smooth arms, to compare with whirl.cloud()
def _whirl():
    """the storm's arms that go on into its eye while we are still deep inside it (15.0 to 16.1 s)"""
    import importlib.util; s = importlib.util.spec_from_file_location("skin_whirl", f"{ROOT}/skin/whirl.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.SINK = (4.0e-5, 1.7e-4); return m          # SINK: its light is gone at 16.7 s, or it sits in the clearing like a pupil
