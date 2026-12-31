"""The two questions of filmcheck.py, taken over for vcheck.py."""
import warp as wp
from land import *


@wp.kernel
def gap(x: wp.array2d(dtype=wp.vec3), L: Land, low: wp.array(dtype=float), bad: wp.array(dtype=int), where: wp.array(dtype=wp.vec4)):
    j, i = wp.tid(); a = x[j, i]; b = x[j, i + 1]; c = x[j + 1, i]; d = x[j + 1, i + 1]; m = float(1e9); at = wp.vec3(0., 0., 0.)
    for v in range(4):
        for u in range(4): s = float(u) * .25; t = float(v) * .25; p = (a * (1. - s) + b * s) * (1. - t) + (c * (1. - s) + d * s) * t; g = p[2] - height(L, p[0], p[1]); at = p if g < m else at; m = wp.min(m, g)
    wp.atomic_min(low, 0, m)
    if m < 0.: k = wp.atomic_add(bad, 0, 1); where[wp.min(k, where.shape[0] - 1)] = wp.vec4(at[0], at[1], at[2], m)


@wp.kernel
def stands(m: wp.uint64, p: wp.array(dtype=wp.vec3), far: float, n: wp.array(dtype=int), worst: wp.array(dtype=float), where: wp.array(dtype=wp.vec4)):
    """A point with no silk above it but silk close below it sticks out through the cloth."""
    i = wp.tid()
    if wp.mesh_query_ray(m, p[i], wp.vec3(0., 0., 1.), 600.).result: return
    r = wp.mesh_query_ray(m, p[i], wp.vec3(0., 0., -1.), far)
    if r.result: k = wp.atomic_add(n, 0, 1); wp.atomic_max(worst, 0, r.t); where[wp.min(k, where.shape[0] - 1)] = wp.vec4(p[i][0], p[i][1], p[i][2], r.t)
