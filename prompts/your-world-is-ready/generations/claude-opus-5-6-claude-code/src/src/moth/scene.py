"""The moth's place. load(sc, t, q) as common/shot.py and film/run.py want it.
q = "still" | "draft" the whole room, "move" the same for run.py: the real attic with its real light.
MOTH_CAM=side in the environment: a camera that stands at the side instead of the camera of the film (only for run.py).
MOTH_ROOM=grey with q=move: only the moth, desk and laptop in grey surroundings, for judging movement. MOTH_HAIR=show|still|draft|move: how many hairs (show)."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import animal
import motion as mo
import room
from common import film, move

SIDE = (np.array([-1.76, .42, 1.37]), np.array([-.04, -.38, 1.08]), 24.)
if os.environ.get("MOTH_CAM") == "side":
    CAMERA = "moth side"
    _cam = film.cam
    film.cam = lambda world, t: SIDE if world == CAMERA else _cam(world, t)             # look.camera only knows places of film.py


def focus(t):
    """sharp on the screen while it is open, on the wings when they open"""
    pos, look, _ = film.cam("moth", t)
    d = float(np.linalg.norm(np.array(look) - pos))
    k = mo.ease(t, 12.8, 13.8)
    return d * (1 - k) + float(np.linalg.norm(np.array([0, -.80, 1.15]) - pos)) * k


def fstop(t):
    return 5.6 + .7 * mo.ease(t, 12.6, 13.2)


class At(float):
    """a number for common/shot.py (its value at the second that is built) and a function of the second for film/run.py"""
    def __new__(cls, f, t):
        o = super().__new__(cls, f(t))
        o.f = f
        return o

    def __call__(self, t):
        return self.f(t)


def load(sc, t, q="draft"):
    t0 = time.time()
    if move.NOW[0] != t:                                     # shot.py and many.py do not call it
        move.begin(t)
    skip = os.environ.get("MOTH_SKIP", "")
    real = q == "move" and os.environ.get("MOTH_ROOM", "real") == "real"      # MOTH_ROOM=grey: the quick test of the movement, gray backdrop and coarse hair
    room.ONE_CLIP = q == "move"                              # in the film: see room.clip_shown()
    if "room" not in skip:
        (room.build(sc, t, "still") if real else room.build_move(sc, q) if q == "move" else room.build(sc, t, q))
        print(f"ROOM {time.time() - t0:.0f} s", flush=True)
    t1 = time.time()
    if "animal" not in skip:
        animal.build(sc, t, os.environ.get("MOTH_HAIR", "show") if real else q)
        print(f"ANIMAL {time.time() - t1:.0f} s", flush=True)
    sc.cycles.transparent_max_bounces = 24
    if real and (mo.switch("MOTH_SOFTSHUTTER", "1", "0") or "0") != "0":      # the shutter opens and closes softly, in all of our pictures alike. Her front leg is so quick at 11.7 s that every tuft of hair on it draws a streak, with a hard shutter the streaks end like the teeth of a comb. Draw with blur=.74: then the blur is as long as that of the other places with their hard .5
        m = sc.render.motion_blur_shutter_curve
        P, W = m.curves[0].points, [(0, 0), (.2, .32), (.5, 1), (.8, .32), (1, 0)]
        while len(P) < len(W):
            P.new(.5, 1)
        for i, w in enumerate(W):
            P[i].location = w
        m.update()
    if os.environ.get("MOTH_CAM") == "side":
        return {}
    return {"fstop": At(fstop, t), "focus": At(focus, t)}
