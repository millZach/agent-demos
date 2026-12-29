"""Parametric solids, optical materials and paths used by the wizard and his instruments."""

import numpy as np
from stage import TAU, V, rgb_alpha


def unit(a):
    return a / np.maximum(1.0e-7, np.linalg.norm(a, axis=-1, keepdims=True))


def surface_of_revolution(origin, axis, profile, segments=68, rotation=0.0):
    """The profile starts at the base. Heights and radii are in the same units."""
    z = unit(np.asarray(axis, dtype="f"))
    seed = V(0, 0, 1) if abs(z[2]) < 0.98 else V(1, 0, 0)
    x = unit(np.cross(seed, z))
    y = np.cross(z, x)
    a = np.linspace(0, TAU, segments + 1, dtype="f")[None, :] + rotation
    h, r = np.array(profile, dtype="f").T
    radial = x * np.cos(a)[..., None] + y * np.sin(a)[..., None]
    xyz = origin + z * h[:, None, None] + radial * r[:, None, None]
    dh = np.gradient(h)
    dr = np.gradient(r)
    normal = unit(dh[:, None, None] * radial - dr[:, None, None] * z)
    return xyz, normal, h[:, None], a


def metal(n, shade="gold", effect=None):
    """Three studio reflections at the lamp, hot pink bottle and luminous kettle."""
    l = np.maximum(0, n @ V(-0.56, -0.65, 0.51))
    b = np.maximum(0, n @ V(0.80, -0.22, 0.554))
    u = np.maximum(0, n @ V(-0.18, 0.897, 0.41))
    s = np.maximum(0, n @ V(-0.31, -0.31, 0.898))
    edge = (1 - np.clip(n[..., 2], 0, 1)) ** 3
    stripe = np.exp(-(((n[..., 0] + 0.79) * 21) ** 2))
    if shade == "gold":
        result = V(65, 27, 14) + (l[..., None] * V(172, 107, 12) + s[..., None] ** 6 * V(81, 64, 21))
        result += (s**44 + stripe)[..., None] * V(225, 237, 181)
        result += (
            b[..., None] ** 3 * V(158, 55, 71)
            + u[..., None] ** 3 * V(24, 159, 152)
            + edge[..., None] * V(156, 100, 36)
        )
    elif shade == "teal":
        result = V(2, 31, 61) + s[..., None] ** 2 * V(3, 108, 146) + u[..., None] * V(6, 186, 211)
        result += edge[..., None] * V(53, 94, 112) + (s**73 + b**13)[..., None] * V(197, 238, 230)
    else:
        result = V(12, 18, 31) + l[..., None] * V(21, 29, 43) + b[..., None] ** 6 * V(58, 13, 46)
        result += (s**38 + stripe * 0.55 + edge**2)[..., None] * V(63, 113, 134)
        result += u[..., None] ** 2 * V(12, 96, 103)
    if effect is not None:
        result += (edge + 0.39 * u)[..., None] * effect
    return result


def oval(st, centre, radii, material="gold", orientation=None, tint=None):
    u = np.linspace(0.0, TAU, 49, dtype="f")[None, :]
    v = np.linspace(-0.5 * np.pi, 0.5 * np.pi, 26, dtype="f")[:, None]
    norm = np.stack(
        [np.cos(u) * np.cos(v), np.broadcast_to(np.sin(v), (26, 49)), np.sin(u) * np.cos(v)], axis=-1
    )
    pts = norm * radii
    norm = unit(norm / np.maximum(0.1, np.asarray(radii, dtype="f")))
    if orientation is not None:
        norm = norm @ orientation.T
        pts = pts @ orientation.T
    st.mesh(pts + centre, rgb_alpha(metal(norm, material, tint)))


def tube(curve, width, sides=12):
    """Rotation-minimizing cross sections along a 3D centerline."""
    d = unit(np.gradient(curve, axis=0))
    n = unit(np.cross(d, V(0, 0, 1)))
    if np.any(np.abs(d[:, 2]) > 0.997):
        # Propagate a nearby normal instead of flipping at an axial tangent.
        for i in np.flatnonzero(np.abs(d[:, 2]) > 0.997):
            n[i] = n[i - 1] if i else V(1, 0, 0)
    b = unit(np.cross(n, d))
    a = np.linspace(0, TAU, sides + 1, dtype="f")
    normal = n[:, None, :] * np.cos(a)[None, :, None] + b[:, None, :] * np.sin(a)[None, :, None]
    return curve[:, None, :] + normal * np.broadcast_to(np.asarray(width, dtype="f"), (len(curve),))[
        :, None, None
    ], normal


def luminous_stream(st, curve, radius, color, opacity=1.0, power=1.0, phase=0.0):
    """A refractive moving jet with two glints and colored edges."""
    if opacity < 0.001:
        return
    xyz, n = tube(curve, radius, 15)
    if color.ndim == 1:
        color = np.tile(color, (len(curve), 1))
    s = np.linspace(0, 1, len(xyz), dtype="f")[:, None]
    nv = np.maximum(0.0, n[..., 2])
    q = np.clip(n @ V(-0.59, -0.48, 0.648), 0.0, 1.0)
    r = np.clip(n @ V(0.84, -0.24, 0.49), 0.0, 1.0)
    edge = (1 - nv) ** 2.65
    spark = (0.5 + 0.5 * np.cos(51 * s - phase * 4.0)) ** 6
    rgba = (0.65 + 0.46 * nv + 0.22 * spark)[..., None] * color[:, None, :]
    rgba += ((1.6 * q**16 + 0.7 * r**23 + 0.6 * edge + 0.23 * nv**11 + 0.49 * spark * q**4) * power)[
        ..., None
    ] * V(220, 242, 255)
    st.mesh(xyz, rgb_alpha(rgba), opacity)
