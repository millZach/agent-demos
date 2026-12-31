"""Hangs the driver x04 (cabman.py) in the front cab. In city/cab.driver(), first lines:
        if i == 0:
            from crowd2 import cabput
            if cabput.put(sc, root, CAR[kind]["at"]):
                return
The file cache/crowd2/A/x04.npz is in the axes of the car, so he only hangs on it. Still picture: the second that is being built (move.NOW). Film: people/moving.py plays him, points and hair with their speed."""
import os

import numpy as np

FILE = "/root/worlds/cache/crowd2/A/{}.npz"


def put(sc, root, at=(0, 0, 0), who="x04", t=None):
    """True = he sits in the car; False = his file is not there"""
    from common import film, move
    from people import person, stuff
    if not os.path.exists(FILE.format(who)):
        return False
    A = person.load(who)
    real = lambda s: s - film.END if s > film.END / 2 else s
    frame = lambda s: float(np.clip((real(s) + 3 - float(A["take0"])) * float(A["fps"]), 0, A["frames"] - 1))      # stored from film second -3 on
    before = set(sc.collection.objects)
    if hasattr(stuff, "HAIR"):
        stuff.HAIR[:] = [None]
    s = move.NOW[0] if t is None else t
    ob = stuff.put(sc, A, frame(s), (0, 0, 0), 0, seed=3, near=False, lod=0, hairs=True)
    for o in set(sc.collection.objects) - before:
        o.parent = root
        o.location, o.rotation_euler = at, (0, 0, 0)
    if move.FILM[0]:
        try:
            from people import moving
        except ImportError:
            print("cabput: people/moving.py is not here, the driver sits still", flush=True)
            return True
        p = dict(id=who, kind="stand", scale=1.0)
        moving.add([moving.One(p, A, ob, getattr(stuff, "HAIR", [None])[0], 0, frame, place=lambda s: (*at, 0.0))])
    return True
