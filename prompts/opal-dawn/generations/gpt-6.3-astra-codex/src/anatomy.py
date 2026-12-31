"""Continuous arm surfaces, from a skinned Mesh Wizard hand to a deltoid.

The rig uses a common study unit (one millimetre on the neutral hand). All
joints live in 3-D before projection. A forearm roll is distributed along
the radius. Fingernails are mounted on the five terminal bones.
"""

from __future__ import annotations

import math

import numpy as np
from numba import njit

from gestures import cross, unit
from kinematics import unit as normalized
from pose import ease
from shoulder import fill_light, mantle
from stage import V, cos, f32, sin


def chain_frames(h, rest):
    """Return an affine frame per bone, centerlines and nail bed normal vectors."""
    s = h.side
    F = unit(h.wrist - h.elbow)
    a = h.shoulder - h.elbow
    a = unit(a - (a @ F) * F)
    n = s * cross(F, a)
    q = float(h.controls[1])
    hand = np.stack((h.axis, h.direction, h.back))

    # The same pronation/supination used to solve the hand drives three skinning bones.
    def turn(t):
        x, z = cos(t) * a + sin(t) * n, cos(t) * n - sin(t) * a
        return np.stack((x, F, z))

    m = np.zeros((20, 3, 3), "f")
    off = np.tile(h.wrist, (20, 1))
    m[0] = np.stack((a, F, n))
    m[18] = turn(q * 0.5)
    m[19] = turn(q)
    half = unit(F + h.direction)
    other = unit(m[19, 2] + h.back)
    lat = unit(-s * cross(half, other))
    m[17] = np.stack((lat, half, -s * cross(lat, half)))
    m[1] = hand * h.scale
    # Parallel transport from each rest phalanx onto the live finger chain.
    v0 = rest[2:17, 1] - rest[2:17, 0]
    v = normalized(v0)
    target = normalized(np.diff(h.joints, axis=1)).reshape(15, 3) @ hand.T
    x, y, z = np.cross(v, target).T
    k = np.zeros((15, 3, 3), "f")
    k[:, 0, 1], k[:, 1, 0] = -z, z
    k[:, 0, 2], k[:, 2, 0] = y, -y
    k[:, 1, 2], k[:, 2, 1] = -x, x
    d = 1 + np.sum(target * v, axis=1)
    transform = np.eye(3, dtype="f") - k + (k @ k) / np.maximum(0.001, d[:, None, None])
    m[2:17] = (transform @ hand) * h.scale
    if h.display > 0:
        # Roll the whole finger progressively, including its nail bed and pad.
        # Each phalanx keeps the same endpoints, so there is no lateral bend.
        amount = V(0, -16, -14, -10, -6) if s < 0 else V(-3, -15, -17, -18, -9)
        roll = np.deg2rad(amount[:, None] * V(0.44, 0.77, 1) * h.display).reshape(
            -1, 1, 1
        )
        tangent = normalized(np.diff(h.joints, axis=1)).reshape(15, 1, 3)
        triad = m[2:17]
        proj = np.sum(triad * tangent, axis=-1, keepdims=True) * tangent
        m[2:17] = (
            proj
            + (triad - proj) * np.cos(roll)
            + np.cross(tangent, triad) * np.sin(roll)
        )
    h.pins = np.empty((5, 4, 3), "f")
    h.pins[:, 0] = rest[2:17:3, 0] @ m[1] + h.wrist
    segment = np.einsum("bi,bij->bj", v0, m[2:17]).reshape(5, 3, 3)
    h.pins[:, 1:] = h.pins[:, :1] + np.cumsum(segment, axis=1)
    off[2:17] = h.pins[:, :3].reshape(-1, 3) - np.einsum(
        "bi,bij->bj", rest[2:17, 0], m[2:17]
    )
    h.tips = h.pins[:, 3].copy()
    h.nail_dir = normalized(segment[:, -1])
    normal = -np.einsum("bi,bij->bj", rest[4:17:3, 2], m[4:17:3])
    normal -= np.sum(normal * h.nail_dir, axis=1)[:, None] * h.nail_dir
    h.nail_up = normalized(normal)
    return m, off


@njit(cache=True, fastmath=True)
def _skin(base, index, weight, m, off):
    out = np.zeros_like(base)
    for i in range(len(base)):
        for j in range(4):
            w = weight[i, j]
            if w < 1e-7:
                continue
            b = index[i, j]
            for ch in range(3):
                out[i, ch] += w * (
                    base[i, 0] * m[b, 0, ch]
                    + base[i, 1] * m[b, 1, ch]
                    + base[i, 2] * m[b, 2, ch]
                    + off[b, ch]
                )
    return out


@njit(cache=True, fastmath=True)
def vertex_normals(verts, triangles, orient):
    normals = np.zeros_like(verts)
    for a, b, c in triangles:
        x, y, z = (
            verts[b, 0] - verts[a, 0],
            verts[b, 1] - verts[a, 1],
            verts[b, 2] - verts[a, 2],
        )
        u, v, w = (
            verts[c, 0] - verts[a, 0],
            verts[c, 1] - verts[a, 1],
            verts[c, 2] - verts[a, 2],
        )
        nx, ny, nz = y * w - z * v, z * u - x * w, x * v - y * u
        f = orient / math.sqrt(max(1e-9, nx * nx + ny * ny + nz * nz))
        for i in (a, b, c):
            normals[i, 0] += nx * f
            normals[i, 1] += ny * f
            normals[i, 2] += nz * f
    for i in range(len(verts)):
        nx, ny, nz = normals[i]
        f = 1 / math.sqrt(max(1e-9, nx * nx + ny * ny + nz * nz))
        normals[i, 0] *= f
        normals[i, 1] *= f
        normals[i, 2] *= f
    return normals


@njit(cache=True, fastmath=True)
def raster(frame, depth, armid, fade, cap, pos, triangles, color, side, far, wrap):
    """Gouraud-shaded, depth-tested indexed mesh."""
    H, W = depth.shape
    for ia, ib, ic in triangles:
        x0, y0, z0 = pos[ia]
        x1, y1, z1 = pos[ib]
        x2, y2, z2 = pos[ic]
        dx1, dy1, dx2, dy2 = x1 - x0, y1 - y0, x2 - x0, y2 - y0
        det = dx1 * dy2 - dy1 * dx2
        if abs(det) < 1e-7:
            continue
        lo = max(0, math.ceil(min(x0, x1, x2)))
        hi = min(W - 1, math.floor(max(x0, x1, x2)))
        top = max(0, math.ceil(min(y0, y1, y2)))
        btm = min(H - 1, math.floor(max(y0, y1, y2)))
        if hi < lo or btm < top:
            continue
        inv = f32(1) / det
        ux, uy = dy2 * inv, -dx2 * inv
        vx, vy = -dy1 * inv, dx1 * inv
        for j in range(top, btm + 1):
            for i in range(lo, hi + 1):
                xp, yp = f32(i) - x0, f32(j) - y0
                b = xp * ux + yp * uy
                if b < -0.00001:
                    continue
                c = xp * vx + yp * vy
                a = f32(1) - b - c
                if a < -0.00001 or c < -0.00001:
                    continue
                z = a * z0 + b * z1 + c * z2
                if z < depth[j, i]:
                    continue
                # Only the far deltoid and upper arm are behind the bias-cut
                # silk. The palm, fingers, elbow and forearm use true depth.
                if side > 0 and far[ia] and wrap[j, i]:
                    continue
                for ch in range(3):
                    frame[j, i, ch] = (
                        a * color[ia, ch] + b * color[ib, ch] + c * color[ic, ch]
                    )
                depth[j, i] = z
                armid[j, i] = side
                fade[j, i] = a * cap[ia] + b * cap[ib] + c * cap[ic]


class Armature:
    def __init__(self, path):
        with np.load(path / "arms.npz", allow_pickle=False) as f:
            self.base = v = f["verts"]
            self.rest = f["bones"]
            self.ring = f["ring"]
            self.faces = f["triangles"]
            weights = f["weights"]
            assert weights.shape == (len(v), 20)
            assert list(f["names"][[0, 1, 17, 18, 19]]) == [
                "Forearm",
                "Hand",
                "WristHalf",
                "ArmTurnHalf",
                "ArmTurn",
            ]
        # Subdivide the final three rows of the forearm at the hinge. These
        # loops allow a round outer elbow and a shorter crease on the inside.
        m = len(self.ring)
        assert np.array_equal(self.ring, np.arange(len(v) - m, len(v)))
        start = len(v) - 4 * m
        assert len(self.faces[self.faces.min(axis=1) >= start]) == 6 * m

        def section(data):
            a = data[start:].reshape(4, m, -1)
            u = np.linspace(0, 3, 13, dtype="f")
            i = u.astype(int).clip(0, 2)
            interp = a[i] + (u - i)[:, None, None] * (a[i + 1] - a[i])
            return np.concatenate(
                (data[:start], interp.reshape(-1, data.shape[1]))
            ).astype("f")

        self.base = v = section(v)
        weights = section(weights)
        self.ring = np.arange(len(v) - m, len(v), dtype="i")
        span = np.arange(start, len(v), dtype="i").reshape(-1, m)
        near = np.roll(span, -1, axis=1)
        faces = np.stack(
            (span[:-1], near[:-1], near[1:], near[1:], span[1:], span[:-1]), axis=-1
        ).reshape(-1, 3)
        self.faces = np.concatenate((self.faces[self.faces.min(axis=1) < start], faces))
        self.index = weights.argsort(axis=1)[:, -4:].astype("i")
        self.weight = np.take_along_axis(weights, self.index, axis=1)
        assert np.allclose(self.weight.sum(1), 1, atol=1e-5)
        # Taper through the wrist while retaining the width of each finger joint.
        x, y, z = v.T
        slim = ease(46, -18, y) * ease(-225, -65, y)
        x *= 1 - 0.115 * slim
        z *= 1 - 0.078 * slim
        self.rim = v[self.ring][:, (0, 2)].copy()
        # Counter the non-uniform spacing of the anatomical elbow ring gradually.
        self.radial = normalized(self.rim - V(2, -4))
        self.corner = np.where(y < -208)[0]
        self.elbow_0 = v[self.corner]
        m = len(self.rim)
        self.dist = V(
            5,
            10,
            16,
            22,
            28,
            34,
            40,
            48,
            55,
            68,
            89,
            110,
            133,
            161,
            189,
            215,
            241,
            258,
            274,
            293,
            311,
            320,
            331,
            343,
            354,
            362,
            368,
            372,
            373,
        )
        self.rad = V(
            33.4,
            33.6,
            33.8,
            34.2,
            34.3,
            34.6,
            34.9,
            35.6,
            36.1,
            37.4,
            38.9,
            41.4,
            43.3,
            45.6,
            46.3,
            47.8,
            49.9,
            51.4,
            52.5,
            53.8,
            54,
            53.3,
            51.7,
            47.2,
            40.2,
            32.8,
            24.8,
            13.1,
            0.14,
        )
        node = np.arange(len(v), len(v) + len(self.rad) * m, dtype="i").reshape(-1, m)
        base = np.vstack((self.ring, node))
        grid = np.stack([base, np.roll(base, -1, axis=1)], axis=2)
        x, y = grid[:-1, :, 0], grid[:-1, :, 1]
        u, w = grid[1:, :, 0], grid[1:, :, 1]
        fans = np.stack([x, y, u, u, y, w], axis=-1).reshape(-1, 3)
        self.tri = np.vstack((self.faces, fans)).astype("i")
        self.crease = np.zeros(len(v) + node.size, "f")
        # A little warmth over the knuckles and at the crease of the elbow.
        self.crease[: len(v)] = np.exp(
            -(((v[:, 1] - 96) / 14) ** 2)
        ) * 0.62 + 0.39 * np.exp(-(((v[:, 1] - 1) / 12) ** 2))
        self.crease[len(v) :] = np.repeat(0.58 * np.exp(-((self.dist / 46) ** 2)), m)
        self.terminal = np.pad(weights[:, 4:17:3].sum(axis=1), (0, node.size))
        self.far = np.pad(np.repeat(self.dist >= 68, m), (len(v), 0))
        self.cap = np.pad(np.repeat(ease(224, 327, self.dist), m), (len(v), 0))

    def pose(self, h):
        m, off = chain_frames(h, self.rest)
        skin = _skin(self.base, self.index, self.weight, m, off)
        # Replace the elbow seam with one shared mitre ring. The normal field
        # goes continuously through the olecranon at every elbow angle.
        a, F, n = m[0]
        E = h.elbow
        U = unit(E - h.shoulder)
        along = unit(F + U)
        middle = unit(h.side * cross(n, along))
        shoulder = unit(h.side * cross(n, U))
        theta = math.acos(float(np.clip(U @ F, -1, 1)))
        bend = sin(theta * 0.5)
        raw_x, raw_z = self.rim.T

        def transition(x, z, d, radial, heading):
            # At full flexion, the skin above the point of the elbow follows
            # a small arc. The inner surface interpolates to the bisector.
            phase = np.clip(d / 48, 0, 1)
            angle = (1 - phase) ** 1.88 * (0.5 * theta)
            outer = (
                radial * np.cos(angle)[..., None] + heading * np.sin(angle)[..., None]
            )
            delta = d * (1 - (1 - phase) ** 2 * bend)
            arc = (
                E + x[..., None] * outer + z[..., None] * n + delta[..., None] * heading
            )
            weight = ease(87, 0, d)
            even = E + x[..., None] * radial + z[..., None] * n + d[..., None] * heading
            span = 1 + 0.36 * bend * ease(0, 25, x)
            into = (x * span)[..., None] * middle - x[..., None] * radial
            crease = even + into * weight[..., None]
            surf = arc + (crease - arc) * ease(-19, 12, x)[..., None]
            return surf - even

        x, y, z = self.elbow_0.T
        distance = np.maximum(0, 295 + y)
        skin[self.corner] += transition(x, z, distance, a, F)
        # Each new ring is a section from the elbow towards the shoulder.
        k = ease(2, 88, self.dist)[:, None]
        u, v = self.radial.T
        sx = (1 - k) * raw_x + k * u[None, :] * self.rad[:, None]
        sz = (1 - k) * raw_z + k * v[None, :] * self.rad[:, None] * 0.98
        regular = E + sx[..., None] * shoulder + sz[..., None] * n
        upper = regular + transition(sx, sz, self.dist[:, None], shoulder, -U)
        arch = np.sin(np.pi * np.clip(self.dist / 318, 0, 1))
        upper += (
            -self.dist[:, None] * U + (arch**2)[:, None] * (3.7 * shoulder + 1.4 * n)
        )[:, None]
        if h.side < 0:
            mantle(upper, self.dist, h)
        return np.concatenate((skin, upper.reshape(-1, 3))).astype("f", copy=False)

    def draw(self, st, h, c, ids, fade):
        from hands import skin_color

        xyz = self.pose(h)
        n = vertex_normals(xyz, self.tri, f32(-h.side))
        tone = skin_color(n, c)
        if h.side < 0:
            fill_light(tone, n, h, c, self.dist, len(self.ring))
        tone -= self.crease[:, None] * V(3.6, 11.3, 10.0)
        tone += self.terminal[:, None] * V(7, -6, 19)
        # Shoulder light is shared with the portrait, so the roots blend in the same key.
        tone += self.cap[:, None] * V(3.1, 3.2, 2.5)
        raster(
            st.frame,
            st.depth,
            ids,
            fade,
            self.cap,
            st.project(xyz),
            self.tri,
            tone,
            h.side,
            self.far,
            st.far_seam,
        )
