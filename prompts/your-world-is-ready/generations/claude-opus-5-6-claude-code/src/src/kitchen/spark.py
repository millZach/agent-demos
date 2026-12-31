"""The moth's point of light as a real lamp in the kitchen (the bright core itself is drawn later, film/join.py). KITCHEN_SPARK=0 leaves it out.
It hangs on the ray from the camera through the picture point where the core will be drawn, a hand's breadth in front of the first thing the ray meets."""
import os

import numpy as np

from common import film, post


def ray(t):
    """camera, direction of the ray (length 1), right and up of the picture"""
    pos, look, lens = film.cam("kitchen", t)
    pos, look = np.array(pos, float), np.array(look, float)
    f = look - pos
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    p = post.pointer("moth", min(max(t, post.PATHS["moth"][0][0]), post.PATHS["moth"][-1][0]))
    k = film.OVER / film.LAPTOP["moth"]["clip"] * 36 / lens
    d = f + r * p[0] * k + u * p[1] * k
    return pos, d / np.linalg.norm(d), r, u


# how far from the camera the lamp hangs, 60 times a second. Made by local/lampfit.py from sparkfit.py's rays (room, cat, woman): .075 or more in front of whatever lies within .045 of the ray, then smoothed
# without ever coming nearer to it. TABLE is written by that script.
TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spark_way.npy")
_way = []
# watts: dark fur needs four times as much as a white wall beside it. So that it is about one and a half to two stops over what lies around it, within a hand's breadth
WATTS = ([8.70, 8.79, 9.00, 9.15, 9.50, 9.68, 9.85, 9.97, 10.10, 10.45, 10.60, 10.80, 11.02, 99.0],
         [0.0, .40, .35, .60, .90, 1.80, 1.80, 1.40, 1.30, 1.20, .80, .45, .40, .40])


def watts(t):
    return float(sum(np.interp(t + d, *WATTS) * w for d, w in ((-.04, .25), (0, .5), (.04, .25))))


def far(t):
    if not _way:
        _way.append(np.load(TABLE))
    return float(np.interp(t, _way[0][0], _way[0][1]))


def at(t):
    o, d, _, _ = ray(t)
    return o + d * far(t)


def build(sc, factor=1.0):
    import bpy

    from common import move
    L = bpy.data.lights.new("SPARK", "POINT")
    L.shadow_soft_size, L.color = .008, post.GLOW_COL
    # without this no ray can run into the lamp itself: no second dot hangs in the window glass, but hair and paint keep their shine (that light is worked out from the lamp's side)
    L.cycles.use_multiple_importance_sampling = False
    ob = bpy.data.objects.new("SPARK", L)
    sc.collection.objects.link(ob)
    ob.visible_camera = False
    move.obj(ob, lambda t: np.block([[np.eye(3), at(t)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]))
    move.num(L, "energy", lambda t: factor * watts(t))
    return ob
