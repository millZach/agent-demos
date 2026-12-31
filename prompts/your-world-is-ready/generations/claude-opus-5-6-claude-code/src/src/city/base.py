"""what all parts of the square share: the plan, the frames of the two streets, dice"""
import math
import os

import numpy as np

from city import plan_changed as plan
from city.geo import frame

CACHE = "/root/worlds/cache/city"
LR = {"R": (26.0, math.radians(plan.ANG_R)), "L": (-26.0, math.radians(plan.ANG_L))}


def axis(side):
    """pivot, direction along the street (away from us), direction into the houses"""
    x, a = LR[side]
    if side == "R":
        return np.array([x, plan.BEND_Y]), np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
    return np.array([x, plan.BEND_Y]), np.array([-math.sin(a), math.cos(a)]), np.array([-math.cos(a), -math.sin(a)])


def axis2(side, s):
    """like axis, but in front of the bend (s < 0) the street is straight"""
    if s >= 0:
        return axis(side)
    k = 1 if side == "R" else -1
    return np.array([26.0 * k, plan.BEND_Y]), np.array([0.0, 1.0]), np.array([float(k), 0.0])


def front(side, s0, s1, out=0.0):
    """frame of a facade on the street from s0 to s1 (metres behind the bend). Local x runs 0 to s1-s0."""
    p, d, m = axis(side)
    o = p + d * (s1 if side == "R" else s0) - m * out
    return frame(o, m)


def flank(side, s, depth, out=0.0):
    """frame of the wall that looks at us at s: local x 0 to depth. On the right x=0 is the street corner, on the left x=depth is."""
    p, d, m = axis(side)
    o = p + d * (s - out) + (0 if side == "R" else m * depth)
    return frame(o, d)


def at(side, s, inn, z=0.0):
    """world point: s metres along the street, inn metres into the houses (negative = over the pavement and road)"""
    p, d, m = axis(side)
    q = p + d * s + m * inn
    return (float(q[0]), float(q[1]), z)


def rng(*k):
    """dice that fall the same way every time for the same words and numbers"""
    return np.random.default_rng([abs(x) * 2 + (x < 0) if isinstance(x, int) else sum(ord(c) * 31 ** i for i, c in enumerate(str(x))) % 2**31 for x in k])
