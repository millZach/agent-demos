"""The square. load(sc, t, q) puts everything into the empty scene sc as it is at second t of the film.
    ./W -m 9 -t 6 src/common/shot.py city 0.0 960x540 48"""
import importlib
import os
import sys
import time
import traceback

import bpy
import numpy as np

SPILL = 24                                             # so many shop windows throw real light on the pavement


def load(sc, t, q="draft"):
    for k in [k for k in sys.modules if k.split(".")[0] in ("people", "signs")]:      # they keep materials of the scene before this one
        del sys.modules[k]
    from common import move
    if not move.FILM[0]:
        move.begin(t)                                                      # a still: everything that follows the second takes this one
    from city import hang, houses, mats, props, rooms, sky, street, tower, town
    hang.STRICT[0] = q in ("still", "move")                                # no stand-in ever in a final picture or in the film: it stops instead
    rooms.GUESTS.clear()
    for m in (mats, houses, hang):
        m.reset()
    T0 = time.time()

    def step(n):
        print(f"  {n}: {time.time() - T0:.1f} s, {len(bpy.data.objects)} objects", flush=True)
    spill = []
    for n, f in (("sky", lambda: sky.build(sc, t)), ("street", lambda: street.build(sc, t)), ("houses", lambda: town.build(sc, t, q, spill)), ("tower", lambda: tower.build(sc, t, spill)),
                 ("signs", lambda: hang.all_signs(sc, t)), ("props", lambda: props.build(sc, t, q)), ("lights", lambda: lights(sc, spill)), ("people", lambda: crowd(sc, t, q))):
        try:
            f()
        except Exception:
            if q in ("still", "move"):
                print("STOP: the square is not complete at", n, flush=True)
                raise
            print("BAD", n, "\n".join(traceback.format_exc().splitlines()[-5:]), flush=True)        # a draft shows what is there
        step(n)
    return {"fstop": 4, "focus": 20}


def lights(sc, spill):
    """light that falls out of the brightest shops"""
    def near(s):
        p = s[0].translation
        return (p.x ** 2 + (p.y + 25) ** 2) ** .5
    for F, w, h, c, lv in sorted(spill, key=near)[:SPILL]:
        l = bpy.data.lights.new("shop light", "AREA")
        l.shape, l.size, l.size_y = "RECTANGLE", w * .9, h
        l.color, l.energy = tuple(float(x) for x in c), 32 * w * h * lv
        l.spread = 2.6
        o = bpy.data.objects.new("shop light", l)
        from city.geo import T
        o.matrix_world = F @ T(0, -.35, 0, rx=-np.pi / 2)
        o.visible_camera = o.visible_glossy = False
        sc.collection.objects.link(o)


def wet(sc, coat=1.0, rough=.055):
    """open umbrellas are wet: a thin film of water that mirrors the big signs above (only in this place)"""
    from people import stuff
    m = stuff._mats.get("canopy")
    for n in m.node_tree.nodes if m else []:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Coat Weight"].default_value, n.inputs["Coat Roughness"].default_value = coat, rough


def calm_lamps(sc, k=.07):
    """head lamps: their mirror image on the wet road stays just below white, and the beam itself draws no white arcs on it (it only lights)"""
    n = 0
    for o in sc.objects:
        if o.type == "LIGHT" and o.name.startswith("headlamp"):
            o.visible_glossy = False
    for m in bpy.data.materials:
        if not (m.name.startswith("CAR_") and m.node_tree) or m.get("calm"):
            continue
        nt = m.node_tree
        for e in [e for e in nt.nodes if e.type == "EMISSION" and e.inputs["Color"].default_value[2] > .5 and e.inputs["Strength"].is_linked]:
            lp, mr, mu = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMath")
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, k
            mu.operation = "MULTIPLY"
            nt.links.new(lp.outputs["Is Glossy Ray"], mr.inputs["Value"])
            nt.links.new(e.inputs["Strength"].links[0].from_socket, mu.inputs[0])
            nt.links.new(mr.outputs["Result"], mu.inputs[1])
            nt.links.new(mu.outputs[0], e.inputs["Strength"])
            n += 1
        m["calm"] = 1
    print("head lamps calmed:", n, flush=True)


def see_in(sc, t, watt=5.0, far=64):
    """car windows one can look through: a clearer pane, a less black lining and a little of the light of the square inside, so that seats and drivers show.
    The front cab has its own lamp (people.cars.cabin)"""
    from mathutils import Vector
    from common import film
    for m in bpy.data.materials:
        if m.name.startswith("CAR_") and m.node_tree:
            for n in m.node_tree.nodes:
                c = n.inputs["Color"].default_value if n.type in ("BSDF_TRANSPARENT", "BSDF_DIFFUSE") else None
                if n.type == "BSDF_TRANSPARENT" and c[0] < .78:
                    n.inputs["Color"].default_value = (.80, .84, .82, 1)
                elif n.type == "BSDF_DIFFUSE" and c[0] < .03:
                    n.inputs["Color"].default_value = (.050, .050, .053, 1)
    from common import move
    from city import drive
    n, cam = 0, [(u, Vector(film.cam("city", u % film.END)[0])) for u in (drive.piece() if move.FILM[0] else [t])]
    ways = {o.name: f for o, f in move.OBJ} if move.FILM[0] else {}
    for o in [o for o in sc.objects if o.name.startswith("car_") and o.type == "MESH"]:
        way = ways.get(o.name)
        if min(((way(u).translation if way else o.location) - c).length for u, c in cam) > far or any(k.type == "LIGHT" and k.name.startswith("cabin") for k in o.children):
            continue
        top = max(v[2] for v in o.bound_box)
        for y in (-3.6, .2, 3.6) if top > 2.6 else (.15, -.95):
            l = bpy.data.lights.new("seen inside", "POINT")
            l.energy, l.color, l.shadow_soft_size = watt * (.6 if y == -.95 else 1.0), (1.0, .90, .78), .16
            k = bpy.data.objects.new("seen inside", l)
            k.parent, k.location = o, (0, y, top - .24)
            k.visible_glossy = k.visible_camera = False
            sc.collection.objects.link(k)
        n += 1
    print("cars one can look into:", n, flush=True)


def crowd(sc, t, q):
    if "people" in os.environ.get("CITY_SKIP", ""):          # to look at the ground alone
        return
    n = len(sc.objects)
    try:
        people = importlib.import_module("people.scene")
        if os.environ.get("CITY_BIRDS"):                     # only for a look: paths of the flock out of another file
            importlib.import_module("people.birdplan").FLOCK[:] = [dict(zip(("cx", "cy", "rx", "ry", "a0", "w", "z", "up", "beat", "ph", "seed"), r)) for r in np.load(os.environ["CITY_BIRDS"]).tolist()]
        people.add(sc, t, q)
        print("people: the real ones", flush=True)
        from city import rooms
        rooms.guests(sc, t)
        wet(sc)
        calm_lamps(sc)
        see_in(sc, t)
    except Exception as e:
        if q in ("still", "move"):                                  # never grey stand-ins in a final picture
            raise
        print("people: stand-ins,", type(e).__name__, str(e)[:100], flush=True)
        if len(sc.objects) - n > 120:                       # most of them are there, only the last things were missing
            print("people: kept what had arrived", flush=True)
            return
        from city import block
        block.people(sc)
