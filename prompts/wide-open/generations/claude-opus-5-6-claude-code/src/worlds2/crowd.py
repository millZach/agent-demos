"""The people of worlds 5 and 7: the real figures of folk/ (jump, wave, lift with a child held up, hang under a parachute)."""
import inspect, math
import numpy as np
import bpy, parts, greet
from kit import *

folk = parts.get("folk")


def only(W):
    """The collection that holds the people of this world, so that a lamp can fall on them alone."""
    n = W.id + "_people"; c = bpy.data.collections.get(n)
    if c is None or c.name not in W.c.children:
        c = bpy.data.collections.new(n); W.c.children.link(c)
    return c


def light(W, name, loc, watts, colour, size):
    """A big soft lamp for the people alone: the light the bright ground and air throw back at them, without touching grass or water."""
    o = W.lamp(name, loc, watts, colour, size); o.data.use_shadow = False; o.light_linking.receiver_collection = only(W); return o


def add(W, name, at, face, kind="jump", size=1.0, tone=None, hair=None, cloth=None, seed=0, best=.45, skirt=1.0, curly=1.0, child=None, hang=None, hops=1):
    """Who comes is decided by folk/api.py from the name (father, mother, girl ...); tone, hair and cloth belong to that person and are not used any more.
    best = seconds after we enter at which this one is at the top of the leap; hops = leaps in one loop (the small boy: 2). child = the one held up (part of the person who lifts it; here only an empty). -> list of dicts"""
    o = folk.person(f"{W.id}_{name}", only(W), seed, tone, hair, cloth, kind, size, skirt, curly); o.parent = W.root; o.location = at; o.rotation_euler = (0, 0, math.radians(face)); out = [dict(o=o, best=best, hops=hops, at=np.array(at, float), move=hang)]
    if child:
        c = add(W, name + "_child", (0, 0, 0), 0, best=best, **child)[0]; c["o"].parent = o; c["o"].location = (0, .10, 1.62); c["carry"] = True; c["o"].rotation_euler = (math.radians(-6), 0, 0); out.append(c)
    return out


def step():
    """Seconds of one beat as folk/api.py counts them (it may change from the old grid to the beat of the music; both are right here)."""
    return clock.MUSIC if "clock.MUSIC" in inspect.getsource(folk._m.person_keys) else clock.BEAT


def keys(W, f0, f1):
    fr = np.arange(f0 - 1, f1 + 2); U = step()
    for g in W.greet:
        if g.get("carry"):
            continue                                        # the child is part of the one who lifts it
        k = g["hops"]; ph = greet.phase(W.n, fr, g["best"], .23 / k if k > 1 else .23, .75 if k == 1 else .89, .09 / k)
        folk.person_keys(g["o"], fr, ph * 2 * U, 0.0, 2.0)
        if g["move"]:
            g["move"](g, fr, f0 - 1)
        else:
            z = greet.yaw(W.n, g["at"][0], g["at"][1], fr); look.keys(g["o"], "rotation_euler", f0 - 1, np.c_[0 * z, 0 * z, z])
