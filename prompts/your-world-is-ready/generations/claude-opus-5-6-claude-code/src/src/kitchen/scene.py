"""The kitchen at second t. Used by common/shot.py and by the film (film/run.py moves it, see common/move.py).
q = "still" | "draft" the whole room, one second of it; "move" the whole room with its own light and everything that moves, she too: this is what run.py draws.
    "grey" (also "move" with her=False, as woman/scene.py calls it): only cat, plant, table, mug, laptop and window frame in grey surroundings, for judging movement.
KITCHEN_SKIP=rain,drops,outside,laundry,her leaves these out (to find what costs time).
KITCHEN_CAM=side in the environment: a camera that stands in front of the windowsill (only for run.py)."""
import importlib
import math
import os

import bpy
import numpy as np

from common import film, move
from kitchen import kit, laptop, room, table, window

CAMERA = "kitchen"
SIDE = {"side": (np.array([.42, -1.22, 1.30]), np.array([.56, .44, 1.16]), 40.), "near": (np.array([.02, -.75, 1.22]), np.array([.47, .44, 1.10]), 52.)}
if os.environ.get("KITCHEN_CAM") in SIDE:
    CAMERA = "kitchen side"
    _cam, _side = film.cam, SIDE[os.environ["KITCHEN_CAM"]]
    film.cam = lambda world, t: _side if world == CAMERA else _cam(world, t)            # look.camera only knows places of film.py


class At(float):
    """a number for common/shot.py (its value at the second that is built) and a function of the second for film/run.py"""
    def __new__(cls, f, t):
        o = super().__new__(cls, f(t))
        o.f = f
        return o

    def __call__(self, t):
        return self.f(t)


def soft(t, T, V):
    """numbers over time without corners: a corner in the focus is seen"""
    from kitchen import motion
    return float(sum(np.interp(t + d, T, V) * w for d, w in ((-.12, .15), (-.06, .2), (0, .3), (.06, .2), (.12, .15))))


def focus(t):
    k = int(float(os.environ.get("KITCHEN_FOCUS", "1")))
    if k:       # the standard since 30 December, 15:36 (KITCHEN_FOCUS=0: the old way, as in raw/rough and raw/rough2). 1: to 7.5 the distance to the laptop's screen (.235 stood still before 5.0, the screen is at .185: 5.7 points of 1280 out of focus), 8.1 to 8.4 it waits for her head to come to it (the lid closes), from 8.5 to 9.4 her cheek (distances: src/kitchen/FROM_WOMAN.md, 15:14), from 9.8 on as before. 2: the room too, from 10.0 on
        T, V = [4.0, 4.2, 4.4, 4.6, 4.8, 5.0, 5.4, 5.8, 6.2, 6.6, 7.0, 7.5, 7.75, 8.0, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8, 8.9, 9.0, 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 9.8, 9.9, 10.0], \
               [.186, .190, .198, .209, .222, .236, .268, .307, .356, .427, .53, .705, .785, .857, .872, .879, .881, .886, .905, .948, 1.005, 1.065, 1.13, 1.20, 1.29, 1.40, 1.53, 1.68, 1.88, 2.16, 2.47, 2.67, 2.74, 2.75]
        return soft(t, T + [10.1, 10.2, 10.3, 10.4, 10.5, 10.6], V + [2.95, 3.2, 3.4, 3.55, 3.65, 3.7]) if k > 1 else soft(t, T, V)
    return soft(t, [5.0, 6.75, 8.25, 9.0, 9.45, 9.75], [.235, .46, .95, 1.50, 2.10, 2.75])


def fstop(t):
    return soft(t, [5, 6.75, 9], [5.6, 4.0, 3.5])


def lights(sc, t):
    w = bpy.data.worlds.new("NIGHT")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    o, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    tc, sp, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0])
    nt.links.new(sp.outputs[2], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = .0, (.075, .060, .052, 1)
    e[1].position, e[1].color = .45, (.020, .027, .039, 1)
    nt.links.new(rp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0
    nt.links.new(bg.outputs[0], o.inputs[0])

    def area(name, pos, at, size, energy, col):
        L = bpy.data.lights.new(name, "AREA")
        L.shape, L.size, L.size_y, L.energy, L.color = "RECTANGLE", size[0], size[1], energy, col
        ob = bpy.data.objects.new(name, L)
        sc.collection.objects.link(ob)
        ob.location = pos
        ob.visible_camera = False
        ob.rotation_euler = (kit.Vector(at) - kit.Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        return ob
    # the low clouds over the city, blue-grey, between the houses
    area("SKY", (.6, 3.6, 5.4), (0, .6, 1.2), (3.6, 2.4), 230, (.56, .72, 1.0))
    bpy.data.objects["SKY"].visible_transmission = False
    # what the shade throws towards the windowsill: from the same place and in the same colour as the bulb, so the shadows agree
    a = kit.Vector((table.LAMP[0], table.LAMP[1], table.LAMP[2] - .012))
    # close to the screen she is only seen as a mirror image in the glass: there she gets more, back to normal before the camera sees her
    her = 82
    for name, at, e, cone in (("LAMP_THROW_CAT", (.46, .38, 1.04), 240, 44), ("LAMP_THROW_HER", (-.05, -.52, 1.27), her, 52)):
        L = bpy.data.lights.new(name, "SPOT")
        L.energy, L.color, L.shadow_soft_size, L.spot_size, L.spot_blend = e, (1.0, .66, .36), .07, math.radians(cone), 1.0
        ob = bpy.data.objects.new(name, L)
        sc.collection.objects.link(ob)
        ob.location = a
        ob.rotation_euler = (kit.Vector(at) - a).to_track_quat("-Z", "Y").to_euler()
        ob.visible_glossy = ob.visible_transmission = ob.visible_camera = False
        if name == "LAMP_THROW_HER":
            move.num(L, "energy", lambda t: soft(t, [5.6, 6.9], [230, 82]))
    # a street lamp lower down on the left, catches rain and iron
    s = area("STREET", (-4.6, 4.6, 2.6), (-.4, 1.2, 1.3), (.3, .3), 60, (1.0, .76, .52))
    # what the wet street and the clouds send in through the glass: a weak grey-blue plane just outside the panes, it only looks inwards
    g = area("WINDOW_GLOW", (0, .815, 1.56), (.10, -1.2, .55), (1.42, 1.0), 2.6, (.52, .68, 1.0))
    g.data.spread = math.radians(140)
    g.visible_transmission = False                                   # otherwise every drop on the glass shines like snow
    # the glow of the city from behind and above the right window: edge light on the cat's back and ears, the plant and the washing
    g = area("CITY_BACK", (.50, .80, 1.86), (.56, .42, 1.02), (.62, .30), 6.5, (.56, .72, 1.0))
    g.visible_transmission = False
    g.data.spread = math.radians(84)                                 # narrow, so that it does not light the stairs outside
    # lamp light that comes back from the table and the window frame onto the side of her that the camera sees: cheek, glasses, sleeve, edge of the hood
    b = area("HER_BOUNCE", (.44, .16, 1.12), (-.04, -.52, 1.26), (.36, .30), 2.4, (1.0, .68, .40))
    b.data.spread = math.radians(62)
    b.visible_glossy = b.visible_transmission = False
    # a little light for the washing on the right, down to the hem: comes from the hall behind the camera
    b = area("WASH_FILL", (.55, -1.75, 1.35), (1.05, -.22, .55), (.4, .4), .30, (1.0, .80, .60))
    b.data.spread = math.radians(40)
    b.visible_glossy = b.visible_transmission = False
    # tube under the hood of the stove
    area("HOOD_TUBE", (-1.67, -.60, 1.464), (-1.70, -.60, .9), (.05, .26), 3.2, (1.0, .84, .60))
    # the same lamp on her hair: golden edge on bun, crown and loose curls (place found by `woman`; straight from the glass it makes yellow clumps)
    b = area("HOOD_HAIR", (-1.45, -1.05, 1.78), (-.02, -.74, 1.27), (.25, .25), 3.5, (1.0, .80, .55))
    b.data.spread = math.radians(40)                                 # narrow: past the panes and past the laptop
    b.visible_glossy = False                                         # but visible to transmission: the gold in hair is light that goes through it


def standin(t):
    """grey figure in her place until she comes"""
    m = kit.paint("STANDIN", (.18, .18, .185), .8, .1)
    sk = kit.paint("STANDIN_SKIN", (.42, .26, .18), .5, .1)
    hr = kit.paint("STANDIN_HAIR", (.03, .018, .012), .5, .1)
    up = t > 8.6
    x = -.06
    T = kit.tube
    T("body", [(x, -.66, .46), (x, -.66, .60), (x, -.65, .78), (x, -.62, .93), (x, -.60, 1.00), (x, -.58, 1.05)], [.15, .155, .145, .15, .12, .05], m, 24, smooth=5, flat=(1, 1.15) if False else None)
    T("legs", [(x + .08, -.66, .50), (x + .10, -.28, .52), (x + .11, -.22, .45), (x + .10, -.24, .05)], [.09, .075, .06, .045], m, 16, smooth=5)
    T("legs", [(x - .08, -.66, .50), (x - .10, -.28, .52), (x - .11, -.22, .45), (x - .10, -.30, .05)], [.09, .075, .06, .045], m, 16, smooth=5)
    T("neck", [(x, -.59, 1.0), (x, -.54, 1.12)], .048, sk, 16)
    h = kit.lathe("head", [(0, -.12), (.05, -.10), (.075, -.05), (.085, .02), (.075, .08), (.04, .115), (0, .12)], sk, 32, loc=(x, -.50, 1.19), squash=(.9, 1.1, 1))
    kit.lathe("hair", [(0, -.05), (.09, -.03), (.10, .03), (.085, .09), (.045, .125), (0, .13)], hr, 32, loc=(x, -.525, 1.205), squash=(.95, 1.05, 1))
    kit.lathe("bun", [(0, -.05), (.04, -.035), (.055, 0), (.04, .035), (0, .05)], hr, 24, loc=(x, -.60, 1.30))
    for s in (-1, 1):
        if up:
            P = [(x + s * .16, -.60, .98), (x + s * .27, -.60, 1.22), (x + s * .05, -.58, 1.46)]
        else:
            P = [(x + s * .16, -.60, .97), (x + s * .24, -.46, .78), (x + s * .09, -.20, .78)]
        T("arm", P[:2] + [np.array(P[1]) * .5 + np.array(P[2]) * .5, P[2]], [.055, .045, .038, .028], m, 16, smooth=6)
        kit.lathe("hand", [(0, -.03), (.03, -.02), (.035, 0), (.03, .02), (0, .03)], sk, 16, loc=P[2])
    kit.box("chair", (x - .20, -.86, .40), (x + .20, -.45, .44), kit.woodmat("CHAIR", (.16, .08, .035)) if hasattr(kit, "woodmat") else m, .01)


def opt(name):
    try:
        return importlib.import_module("kitchen." + name)
    except ModuleNotFoundError as e:
        if e.name != "kitchen." + name:
            raise
        print("not there yet:", name, flush=True)


def simple(sc, t):
    """grey surroundings: window frame, table, a wall, a floor, one large soft light and the lamp"""
    g = kit.NT("GREY")
    g = g.surf(g.bsdf(Base_Color=(.30, .30, .30), Roughness=.7))
    window.frame()
    y = room.YW
    for a, b in (((-2, y, 0), (-.79, y + .2, 2.5)), ((.79, y, 0), (2.6, y + .2, 2.5)), ((-.79, y, 0), (.79, y + .2, .92)), ((-2, -3, -.05), (2.6, y + .2, 0))):
        kit.box("grey", a, b, g, 0)
    kit.box("table_top", (-.70, -.39, table.ZT - .027), (.70, .448, table.ZT), g, .004)
    kit.box("table_block", (-.60, -.30, 0), (-.55, .40, .7), g, .004), kit.box("table_block", (.55, -.30, 0), (.60, .40, .7), g, .004)
    w = bpy.data.worlds.new("GREY_SKY")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.10, .12, .16, 1)
    for name, pos, at, size, e, col in (("BIG", (-.9, -1.9, 2.3), (.5, .4, 1.0), 1.4, 38, (1, .95, .88)), ("LAMP", (table.LAMP[0], table.LAMP[1], table.LAMP[2]), (.5, .4, 1.05), .12, 7, (1, .72, .42)), ("BACK", (.9, 1.7, 2.2), (.5, .4, 1.0), .8, 22, (.6, .75, 1))):
        L = bpy.data.lights.new(name, "AREA")
        L.size, L.energy, L.color = size, e, col
        ob = bpy.data.objects.new(name, L)
        sc.collection.objects.link(ob)
        ob.location, ob.visible_camera = pos, False
        ob.visible_glossy = ob.visible_transmission = False            # otherwise the lamps hang in the panes as white cards
        ob.rotation_euler = (kit.Vector(at) - kit.Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def load(sc, t, q="draft", her=True):
    kit.begin(sc)
    if move.NOW[0] != t:                                               # shot.py and jump.py do not call it
        move.begin(t)
    skip = os.environ.get("KITCHEN_SKIP", "").split(",")
    grey = q == "grey" or q == "move" and not her
    fur = "move" if grey else "draft" if q == "move" else q            # the cat: every 5th, every 2nd, every hair
    if grey:
        simple(sc, t)
        laptop.build(sc, t)
        table.mug((-.27, -.12, table.ZT))
    else:
        room.build()
        window.build(skip)
        laptop.build(sc, t)
        table.build()
        lights(sc, t)
        if "laundry" not in skip:
            opt("laundry").build(sc, t, q)
    opt("plant").build(sc, t, q)
    opt("track").build(sc, t, fur)
    if float(os.environ.get("KITCHEN_SPARK", "1")):                      # the moth's point of light as a real lamp; the number is a factor on its strength
        opt("spark").build(sc, float(os.environ.get("KITCHEN_SPARK", "1")))
    if her and "her" not in skip:
        try:
            from woman import scene as woman
            woman.add(sc, t, "move" if grey else q)
        except (ImportError, AttributeError) as e:
            print("stand-in for the woman:", e, flush=True)
            standin(t)
    for w in os.environ.get("KITCHEN_TEST", "").split(";"):              # only for trials: crop=x0,x1,y0,y1 (0 to 1, y from below); prefilter=FAST; passes=RGB; clamp=3
        k, _, v = w.partition("=")
        if k == "crop":
            r = sc.render
            r.use_border = r.use_crop_to_border = True
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (float(x) for x in v.split(","))
        elif k == "prefilter":
            sc.cycles.denoising_prefilter = v
        elif k == "passes":
            sc.cycles.denoising_input_passes = v
        elif k == "clamp":
            sc.cycles.sample_clamp_indirect = float(v)
    if os.environ.get("KITCHEN_CAM") in SIDE:
        return {}
    return {"fstop": At(fstop, t), "focus": At(focus, t)}
