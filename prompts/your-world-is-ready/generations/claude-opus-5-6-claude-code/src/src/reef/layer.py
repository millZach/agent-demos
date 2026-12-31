"""The pointer of the reef, the living shrimp, as a layer of its own: it already swims over the moth's picture before 14.25 s, when only `moth` is drawn (until 12-30 it was missing there and came up like a ghost at 14.3 s).
Same shrimp, same light, same way as in the reef's own pictures. The camera stands still and sees exactly the clip on the shell (the moth's wide picture), everything but the shrimp is invisible to it.

    WALL_HOLE=1 ./W -m 6 -t 4 src/reef/layer.py shrimp 13.6 14.72 1280x720 48 wide fps=30 q=move from=<round>       -> raw/<round>/shrimp/w#####.exr with alpha; join.py lays them on
"""
import os
import sys
import types

import bpy

sys.path[:0] = [p for p in ("/root/worlds/src", "/root/worlds") if p not in sys.path]
from common import film, move

T0 = film.EDGE["reef"]
OFF = "ground,things,fish,far,bits"                                    # they throw no light on the shrimp that one could see


def load(sc, t, q="move"):
    os.environ["REEF_OFF"] = OFF
    from reef import scene
    got = scene.load(sc, max(t, T0), "still" if q == "move" else q)
    r = sc.render
    r.film_transparent = True
    n = 0
    for ob in bpy.data.objects:
        if ob.type in ("MESH", "CURVE", "CURVES", "VOLUME", "POINTCLOUD") and ob.name != "POINTER_SHRIMP":
            ob.visible_camera = False; n += 1
    print("LAYER: seen by the camera only", [o.name for o in bpy.data.objects if o.type == "MESH" and o.visible_camera], "invisible", n, flush=True)
    held = lambda f: (lambda t: f(max(t, T0)))                         # the reef itself begins at 14.2 s: what throws light or shadow on the shrimp stands still until then
    move.PTS[:] = [(ob, f) for ob, f in move.PTS if ob.name == "POINTER_SHRIMP"]
    move.OBJ[:], move.LOC[:] = [], []
    move.NUM[:] = [(h, k, held(f)) for h, k, f in move.NUM]
    move.CALL[:] = [held(f) for f in move.CALL]
    at = lambda f: (lambda t: f(T0)) if callable(f) else f
    return {k: at(v) for k, v in (got or {}).items()}


_cam = film.cam
film.cam = lambda w, t: _cam("reef", T0) if w == "shrimp" else _cam(w, t)              # the moment in which the clip on the shell is the whole picture
m = types.ModuleType("shrimp.scene"); m.load, m.CAMERA = load, "shrimp"
p = types.ModuleType("shrimp"); p.scene, p.__path__ = m, []
sys.modules["shrimp"], sys.modules["shrimp.scene"] = p, m

if __name__ == "__main__":
    assert os.environ.get("WALL_HOLE"), "WALL_HOLE=1 belongs in front of ./W, or the pictures get no alpha"
    f = "/root/worlds/src/film/run.py"
    exec(compile(open(f).read(), f, "exec"))
