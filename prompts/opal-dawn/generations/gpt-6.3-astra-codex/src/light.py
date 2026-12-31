"""Depth-aware radiance for glove LEDs, stardust and kinetic linework."""

import math

import numpy as np
from numba import njit

from stage import TAU, V, f32


@njit(cache=True, fastmath=True)
def _flares(frame, depth, pts, col, radii, scale, mode):
    h, w = depth.shape
    for k in range(len(pts)):
        cx, cy, z = pts[k]
        r = max(0.65, radii[k] * scale)
        b = r * 3.7
        y0, y1 = max(0, int(cy - b)), min(h, int(cy + b) + 1)
        x0, x1 = max(0, int(cx - b)), min(w, int(cx + b) + 1)
        r2 = 1 / (r * r)
        for j in range(y0, y1):
            yy = (j - cy) ** 2 * r2
            for i in range(x0, x1):
                if z + 1.2 < depth[j, i]:
                    continue
                xx = (i - cx) ** 2 * r2
                q = xx + yy
                if q > 13.7:
                    continue
                k0 = math.exp(-q * 1.32)
                gain = 0.975 * k0 + 0.10 * math.exp(-q * 0.245)
                if mode == 1:
                    gain += 0.48 * math.exp(-xx * 0.23 - yy * 49) + 0.72 * math.exp(
                        -xx * 62 - yy * 0.31
                    )
                elif mode == 2:
                    gain += 0.21 * math.exp(-q * 0.185)
                for c in range(3):
                    frame[j, i, c] += gain * col[k, c]


def points(st, xyz, rgb, radii, mode=0):
    xyz = np.asarray(xyz, dtype="f").reshape(-1, 3)
    p = st.project(xyz)
    col = np.ascontiguousarray(np.broadcast_to(np.asarray(rgb, dtype="f"), (len(p), 3)))
    sizes = np.ascontiguousarray(
        np.broadcast_to(np.asarray(radii, dtype="f"), (len(p),))
    )
    _flares(st.frame, st.depth, p, col, sizes, f32(st.scale), mode)


def ribbon(st, xyz, color, width=1.0, opacity=1.0, additive=True):
    """A textured line between samples. Width is the half-width in study units."""
    p = np.asarray(xyz, dtype="f")
    if p.shape[0] < 2:
        return
    d = np.empty_like(p)
    d[1:-1] = p[2:] - p[:-2]
    d[0] = p[1] - p[0]
    d[-1] = p[-1] - p[-2]
    right = np.column_stack((-d[:, 1], d[:, 0], np.zeros(len(p), "f")))
    right *= np.expand_dims(
        np.asarray(width, dtype="f") / np.maximum(0.01, np.sqrt((right**2).sum(1))), -1
    )
    xyz = np.stack((p - right, p, p + right), 1)
    rgba = np.empty((len(p), 3, 4), dtype="f")
    rgba[:, :, :3] = np.broadcast_to(color, (len(p), 3))[:, None, :]
    rgba[:, :, 3] = np.asarray(opacity, dtype="f")[..., None] * V(0, 1, 0)
    st.mesh(xyz, rgba, additive=additive)


def gold_ring(st, center, radii, slant, phase, bright, width=1.85):
    u = np.linspace(0, TAU, 211, dtype="f")
    x = np.cos(u) * radii[0]
    y = np.sin(u) * radii[1]
    z = np.sin(u) * radii[2]
    xyz = np.column_stack(
        (
            np.cos(slant) * x - np.sin(slant) * y,
            np.sin(slant) * x + np.cos(slant) * y,
            z,
        )
    ) + V(*center)
    s = (0.46 + 0.53 * np.sin(3 * u + phase) ** 6) * bright
    color = s[:, None] * V(253, 169, 64)
    ribbon(st, xyz, color, width * 3.5, 0.11)
    ribbon(st, xyz, color, width, 1.0)

    # The sharp glints travel continuously along the orbit, separate from line sampling.
    v = np.arange(6) * TAU / 6 - phase / 3
    j = np.cos(v) * radii[0]
    k = np.sin(v) * radii[1]
    dust = np.column_stack(
        (
            np.cos(slant) * j - np.sin(slant) * k,
            np.sin(slant) * j + np.cos(slant) * k,
            np.sin(v) * radii[2],
        )
    ) + V(*center)
    points(st, dust, V(245, 186, 98) * bright, 2.7, 1)
