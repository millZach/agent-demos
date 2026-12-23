"""Somebody looks up, sees us and is overjoyed. Until `see` they are busy with something across the way (turned aside, a small bob in the knees), then they turn to us and leap.
In the petals of the flower (before `hide`, a moment nobody sees them) they dance towards us as always."""
import inspect, math
import numpy as np
import clock, wkit

P = 2 * clock.MUSIC                                         # one round of the 16 phases = two beats of the music
AIR = dict(ama=.50, yara=.48, rosa=.36, tomas=.48, opa=.30, kito=.54, mila=.52)      # part of a jump spent in the air (folk/crew.py)


def ground(kind_air):
    return kind_air + (1 - kind_air) * .5                   # deepest point of the crouch


def dance(o, fr, phi, folk):
    """phi = rounds danced so far, for every frame. (folk/ counts in clock.BEAT or clock.MUSIC, whichever stands in its code.)"""
    unit = clock.MUSIC if "clock.MUSIC" in inspect.getsource(folk._m.person_keys) else clock.BEAT; folk.person_keys(o, fr, np.asarray(phi) * 2 * unit, 0)


def greet(o, fr, T, ph, folk, see, hide=44.0, aside=70.0, air=None):
    """air = part of the jump in the air, None for those who stay on their feet. aside = degrees they are turned away (sign: which way)."""
    T = np.asarray(T, float)
    if air:
        amp, w, wait = .075, 2 * math.pi / 1.4, lambda t: ground(air) + .075 * math.sin(2 * math.pi / 1.4 * (t - see)); v0 = amp * w
        ease = .28
    else:
        v0 = .45 / P; wait = lambda t: ph + see / P + v0 * (t - see); ease = .45
    go = lambda d: wait(see) + (v0 * d + (1 / P - v0) * (d * d / (2 * ease) if d < ease else d - ease / 2))       # the speed swells from the waiting to the dancing
    phi = np.array([ph + t / P if t < hide else wait(t) if t < see else go(t - see) for t in T]); dance(o, fr, phi, folk)
    if "z0" not in o:
        o["z0"] = float(o.rotation_euler[2])
    a = np.array([0 if t < hide else 1 - clock.smoother(see, see + .55, t) for t in T]); wkit.keys(o, "rotation_euler", fr, np.stack([0 * a, 0 * a, o["z0"] + np.radians(aside) * a], 1))
