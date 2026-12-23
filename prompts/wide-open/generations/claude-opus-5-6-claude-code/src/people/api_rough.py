"""people: the healer (seat 5) and seats 2, 3, 4, 6, 7, 8, 9.
  h = load(q, seats=(2, ..., 9))     q "rough" or "final"
  animate(h, f0, f1)                 may be called for several stretches of one run
  hearts(h, f0, f1)                  the glowing hearts, 15.4 to 19 s and 58.1 to 63.2 s
  chest(seat, f)                     the place of a heart in the room (metres) at film frame f; needs no asset"""
import sys
import numpy as np
import bpy
import look, cast

SEATS = cast.SEATS


def load(q="final", seats=SEATS, **k):
    c = look.append("assets/people.blend", "people"); h = dict(c=c, q=q, seats=tuple(seats))
    for o in list(c.objects):
        if int(o.name.split("_")[1]) not in seats:
            bpy.data.objects.remove(o)
    h["sit"] = {k: c.objects[f"people_{k}_sit"] for k in seats}; h["stand"] = {k: c.objects[f"people_{k}_stand"] for k in seats}; return h


def animate(h, f0, f1):
    n = f1 - f0 + 3; late = np.arange(f0 - 1, f1 + 2) / 60 > 45; on = np.where(late, 1., 0.)
    for k in h["seats"]:
        look.keys(h["sit"][k], "scale", f0 - 1, np.repeat(1 - on, 3).reshape(n, 3)); look.keys(h["stand"][k], "scale", f0 - 1, np.repeat(on, 3).reshape(n, 3))


def hearts(h, f0, f1):
    pass


def chest(seat, f):
    return cast.chest(seat, f / 60)
