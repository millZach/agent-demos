"""Rays from one point against a mesh, on the processor: distance (-1: nothing), triangle and place in it."""
import numpy as np, warp as wp


@wp.kernel
def shoot(mesh: wp.uint64, eye: wp.vec3, D: wp.array(dtype=wp.vec3), d: wp.array(dtype=float), f: wp.array(dtype=int), b: wp.array(dtype=wp.vec3)):
    i = wp.tid(); q = wp.mesh_query_ray(mesh, eye, D[i], 1e5); d[i] = -1.
    if q.result: d[i] = q.t; f[i] = q.face; b[i] = wp.vec3(q.u, q.v, 1. - q.u - q.v)


def cast(M, eye, D):
    n = len(D); d, f, b = wp.zeros(n, dtype=float, device='cpu'), wp.zeros(n, dtype=int, device='cpu'), wp.zeros(n, dtype=wp.vec3, device='cpu'); wp.launch(shoot, n, [M.id, wp.vec3(*[float(v) for v in eye]), wp.array(D, dtype=wp.vec3, device='cpu')], [d, f, b], device='cpu'); return d.numpy(), f.numpy(), b.numpy()
