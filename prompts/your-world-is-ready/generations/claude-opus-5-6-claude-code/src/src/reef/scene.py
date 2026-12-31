"""The reef at second t. Used by common/shot.py"""
import importlib
import os

import bpy
import numpy as np


# REEF_SIDE=1 ./W ... src/film/run.py reef ... from=move1_side: the same film from a camera that stands still at the right side of the shell, for judging contact and joints
if os.environ.get("REEF_SIDE"):
    from common import film as _film
    from reef import place as _pl
    _cam, _side = _film.cam, tuple(np.array(q) for q in (_pl.C + _pl.U*1.75 + _pl.NH*.30 + _pl.Z*.28, _pl.C + _pl.NH*.42 - _pl.Z*.02))
    _film.cam = lambda w, t: (*_side, 28.0) if w == "reef_side" else _cam(w, t)
    CAMERA = _pl.SEEN_FROM = "reef_side"


def plain(pl, water):
    """grey desk, grey sand"""
    from reef.bl import data, material, mesh
    from reef.ground import filled
    m, n = material("SIMPLE")
    water.finish(n, n.principled(Base_Color=(.40, .38, .34), Roughness=.8))
    d = data("rock_desk")
    mesh("ROCK_DESK", filled(d["V"]), d["F"], m)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 10, pl.SAND)); bpy.context.object.data.materials.append(m)


def load(sc, t, q="draft"):
    if q == "move" and not os.environ.get("REEF_GREY"):              # a film shows the whole reef. Only for judging movement quickly: REEF_GREY=1 in front of ./W
        q = "still"
    from reef import animal, place as pl, shell, water
    off = os.environ.get("REEF_OFF", "").split(",")
    water.setup(sc, t)
    shell.put(sc, t)
    if "animal" not in off:
        animal.put(sc, t, q)
    if q == "move":                                                   # REEF_GREY=1, for judging movement: the maker, its shell, the desk, the school, the sand and the bubbles. The rest is grey
        from reef import bits, fish
        fish.put(sc, t, q); bits.put(sc, t, q)
        plain(pl, water)
        off = ["ground", "things", "fish", "far", "bits"]
    for name in ("ground", "things", "fish", "far", "bits"):
        if name in off or not os.path.exists(f"/root/worlds/src/reef/{name}.py"):
            continue
        importlib.import_module(f"reef.{name}").put(sc, t, q)
    if q != "move" and "ground" in off or not os.path.exists("/root/worlds/src/reef/ground.py"):
        from reef.bl import material
        m, n = material("SIMPLE")
        water.finish(n, n.principled(Base_Color=(.5, .46, .38), Roughness=.8))
        for loc, s in (((0, 10, pl.SAND), 40), ):
            bpy.ops.mesh.primitive_plane_add(size=s, location=loc); bpy.context.object.data.materials.append(m)
        bpy.ops.mesh.primitive_cube_add(size=1, location=tuple(pl.shell(0, .12, 0)[:2]) + (pl.DESK - .34,), scale=(1.1, .75, .64), rotation=(0, 0, np.radians(-38)))
        bpy.context.object.data.materials.append(m)
    # the lens: sharp from the eye to the screen, the distance a little soft
    from common import film, move

    def stop(t):
        return 9.0 - 3.4 * float(np.clip((t - 16.7) / 1.5, 0, 1))

    def focus(t):
        j = float(np.clip((t - 15.8) / .8, 0, 1))                      # first the screen, then the space between eye and screen
        return (1 - .24 * j * j * (3 - 2 * j)) * film.distance("reef", t)

    if pl.SEEN_FROM != "reef":
        return {}
    return {"fstop": stop, "focus": focus} if move.FILM[0] else {"fstop": stop(t), "focus": focus(t)}
