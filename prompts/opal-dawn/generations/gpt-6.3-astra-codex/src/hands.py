"""Bare, articulated hands with a separate lacquer surface on each nail."""

from __future__ import annotations

import cv2 as cv
import numpy as np
from numba import njit
from scipy.interpolate import CubicSpline

from anatomy import Armature, chain_frames
from cues import Cue
from filament import Thread
from gestures import Hand
from kinematics import unit as normalized
from light import points, ribbon
from pose import Pose, ease
from shoulder import join
from stage import V, rgb_alpha, smooth


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def skin_color(n, c):
    """Soft ramps and a narrow pearl key, in the palette of the approved study."""
    nz = np.abs(n[..., 2])
    key = n @ V(-0.511, -0.764, 0.386)
    rim = n @ V(0.57, -0.735, 0.368)
    rgb = mix(V(156, 77, 71), V(224, 147, 133), ease(-0.69, -0.117, key))
    rgb = mix(rgb, V(247, 186, 171), ease(-0.285, 0.67, key))
    rgb += V(10, 16, 17) * ease(0.54, 0.99, key)[:, None]
    rgb += V(7, 17, 19) * ease(0.86, 1, key)[:, None] ** 3
    rgb += V(20, 28, 30) * ease(0.57, 1, rim)[:, None]
    fresnel = (1 - ease(0.13, 0.51, nz)) * ease(-0.38, 0.13, 0.32 * n[:, 0] - n[:, 1])
    rgb = mix(rgb, V(255, 243, 237), fresnel * (0.74 + 0.23 * c.open))
    border = 1 - ease(0.052, 0.26, nz)
    rgb = mix(rgb, V(135, 68, 72), 0.7 * border)
    return (rgb * (0.994 - 0.082 * c.tuck + 0.016 * c.dawn + 0.075 * c.flash)).astype(
        "f"
    )


def luminous_color(c, h):
    # Five distinct tones pulled from the silk, with violet in the shadow band.
    jewel = np.asarray(
        [
            [170, 60, 255],
            [183, 62, 255],
            [255, 112, 207],
            [159, 64, 255],
            [255, 74, 196],
        ],
        "f",
    )
    phase = (0.5 + 0.5 * np.cos(c.phase * 6 + h.phase * 0.87 + 1.4 * h.side)) ** 2
    return mix(jewel, V(218, 156, 255), phase * (0.46 - 0.31 * h.display))


LENGTH = V(24.9, 23.55, 23.6, 22.5, 21.46)
HEIGHT = V(13.69, 8.86, 8.75, 7.91, 6.27)
RADIUS = V(9.67, 8.01, 7.98, 7.74, 7.15)


def polish_point(h):
    return (
        h.tips
        + (h.nail_dir * (LENGTH * 0.28)[:, None] + h.nail_up * (HEIGHT * 0.96)[:, None])
        * h.scale
    )


def manicure(st, h, c):
    direction, dors = h.nail_dir, h.nail_up
    width = normalized(np.cross(direction, dors))
    edge = V(-1.0, -0.82, -0.68, -0.51, -0.25, 0, 0.25, 0.5, 0.68, 0.82, 1)
    pf = V(-0.74, -0.70, -0.57, -0.36, -0.13, 0.10, 0.24, 0.34, 0.396, 0.415)
    size = V(0.1, 0.64, 0.923, 1, 0.982, 0.935, 0.816, 0.614, 0.324, 0.08)
    cap = V(0.885, 0.93, 0.98, 1.015, 1.046, 1.02, 0.96, 0.916, 0.902, 0.895)
    tone = luminous_color(c, h)
    # A shallow almond dome with a tiny ridge and a traveling lacquer highlight.
    centers = h.tips[:, None] + h.scale * (
        (LENGTH[:, None] * pf)[..., None] * direction[:, None]
        + (HEIGHT[:, None] * cap + 0.61)[..., None] * dors[:, None]
    )
    across = (
        (RADIUS * h.scale)[:, None, None] * size[None, :, None] * edge[None, None, :]
    )
    shape = centers[:, :, None] + across[..., None] * width[:, None, None]
    shape -= (
        ((2.64 * size[None, :, None] * edge**2)[..., None])
        * dors[:, None, None]
        * h.scale
    )
    varnish = mix(
        tone[:, None, None, :] * 0.65,
        V(255, 193, 255),
        (0.93 - 0.70 * edge**2)[None, None, :] * 0.42,
    )
    glint = edge[None, None, :] + 0.19 + 0.40 * width[:, 2, None, None]
    shine = np.exp(-(((pf[None, :, None] + 0.17) / 0.469) ** 4) - (glint / 0.218) ** 2)
    nail = (
        varnish
        + (h.strength * 66 + 13)[:, None, None, None] * V(0.93, 0.55, 0.98)
        + shine[..., None] * V(133, 165, 125)
    )
    color = rgb_alpha(nail)
    for j in range(5):
        st.mesh(shape[j], color[j])
    h.polish = polish_point(h)
    light = np.clip(0.66 + 0.58 * dors[:, 2], 0.16, 1.0)
    pulse = (
        h.strength * (0.78 + 0.35 * c.beat + 0.41 * h.flourish + 0.23 * c.wave) * light
    )
    color = tone * pulse[:, None] * (0.53 - 0.17 * h.display)
    center = h.polish + V(0, 0, 2.7)
    points(st, center, color * 0.42, 5.89 * h.scale, 2)
    points(st, center, color * 0.245, 14.3 * h.scale, 2)
    points(st, center, color * 0.062, 22 * h.scale, 2)
    points(st, center + V(0, -2, 0), color * 0.43, 2.67 * h.scale, 1)


def trace(st, h, c, history):
    p = history.copy()
    p[0] = h.polish
    u = np.linspace(0, 1, len(p), dtype="f")
    weight = (1 - u) ** 1.67
    col = luminous_color(c, h)
    for i in range(5):
        pt = p[:, i] + V(0, 0, 5)
        gain = h.strength[i] * (0.86 + 0.40 * h.flourish + 0.19 * c.dawn)
        length = float(np.linalg.norm(pt[0] - pt[-1]))
        if length < 3:
            continue
        power = weight * gain * smooth(1, 38, length)
        ribbon(
            st,
            pt,
            col[i] * V(0.94, 0.59, 0.95),
            4.38 * weight + 1.18,
            power * 0.382,
            additive=False,
        )
        ribbon(st, pt, col[i] * V(0.89, 0.73, 1.0), 2.78 * weight + 0.78, power * 0.72)
        ribbon(st, pt, col[i], 10.8 * weight + 2.6, power * 0.192)
        points(st, pt[1::2], power[1::2, None] * col[i] * 0.32, 2.87 * h.scale, 0)


@njit(cache=True, fastmath=True)
def contour(frame, depth, ids, cap, radius):
    height, width = ids.shape
    for j in range(radius, height - radius):
        for i in range(radius, width - radius):
            who = ids[j, i]
            if who == 0:
                continue
            z = depth[j, i]
            # Outer contour and the few places where one finger crosses another.
            edge = 0.0
            occlusion = 0.0
            for di, dj in ((-radius, 0), (radius, 0), (0, -radius), (0, radius)):
                dz = z - depth[j + dj, i + di]
                if ids[j + dj, i + di] != who:
                    edge = max(edge, min(1.0, 0.24 + abs(dz) / 67))
                else:
                    edge = max(edge, min(1.0, max(0.0, dz - 8 * radius) / 8))
                    occlusion = max(
                        occlusion, min(1.0, max(0.0, -dz - 6 * radius) / 12)
                    )
            q = (edge * 0.51 + occlusion * 0.26) * (1 - cap[j, i] * 0.97)
            frame[j, i, 0] += q * (113 - frame[j, i, 0])
            frame[j, i, 1] += q * (48 - frame[j, i, 1])
            frame[j, i, 2] += q * (62 - frame[j, i, 2])


@njit(cache=True, fastmath=True)
def contact(frame, depth, ids, shadow, shade, fade):
    # Shadows cast by the arms on the silk/face. Only nearby receiving
    # surfaces are included. The two scales give a hard core and penumbra.
    H, W = depth.shape
    for y in range(3, H - 3):
        for x in range(2, W - 2):
            if ids[y, x] > 0 or depth[y, x] < -118:
                continue
            a = 0.152 * shadow[y // 4, x // 4] + 0.134 * shade[y // 4, x // 4]
            if ids[y, x] < 0:
                a *= fade[y, x]
            if a < 0.003:
                continue
            frame[y, x, 0] *= 1 - 0.67 * a
            frame[y, x, 1] *= 1 - 1.21 * a
            frame[y, x, 2] *= 1 - 0.89 * a


def shadow_pass(st, ids, fade):
    w, h = (st.width + 3) // 4, (st.n + 3) // 4
    src = cv.resize(
        np.abs(ids).astype("f") * (1 - fade), (w, h), interpolation=cv.INTER_AREA
    )

    def lobe(shift, blur):
        sigma = max(0.52, st.scale * blur / 4)
        softened = cv.GaussianBlur(src, (0, 0), sigma)
        delta = shift * st.scale / 4
        return cv.warpAffine(
            softened,
            np.array([[1, 0, 0.46 * delta], [0, 1, delta]], "f"),
            (w, h),
            flags=cv.INTER_LINEAR,
        )

    return lobe(6, 4.3), lobe(16, 15.0)


class Arms:
    def __init__(self, path):
        self.model = Armature(path)
        # Derive a continuous time-domain trail from the actual skinned phalanges.
        poses = []
        for t in np.linspace(0, 15, 481)[:-1]:
            c = Cue(t)
            p = Pose(c)
            row = []
            for side in (-1, 1):
                h = Hand(p.shoulder(side), c, side)
                chain_frames(h, self.model.rest)
                row.append(polish_point(h))
            poses.append(row)
        self.history = CubicSpline(
            np.linspace(0, 15, 481), np.array(poses + [poses[0]]), bc_type="periodic"
        )
        self.light = Thread(self.history)

    def draw(self, st, pose):
        c = pose.c
        pair = [pose.right_arm, Hand(pose.shoulder(1), c, 1)]
        ids = np.zeros(st.depth.shape, "int8")
        fade = np.zeros_like(st.depth)
        st.far_seam = np.zeros(st.depth.shape, "uint8")
        cv.fillPoly(st.far_seam, [np.rint(st.wrap * 16).astype("i")], 1, shift=4)
        # Freeze this stencil before either arm writes to the depth buffer.
        st.far_seam[st.depth <= -72] = 0
        patches = []
        for h in pair:
            cx, cy, _ = st.project(h.shoulder[None, :])[0]
            radius = round(187 * st.scale)
            here = np.s_[
                max(0, int(cy) - radius) : int(cy) + radius,
                max(0, int(cx) - radius) : int(cx) + radius,
            ]
            patches.append((here, st.frame[here].copy(), st.depth[here].copy(), h.side))
        for h in pair:
            self.model.draw(st, h, c, ids, fade)
        contour(st.frame, st.depth, ids, fade, max(1, round(st.scale * 0.86)))
        # The upper arm casts less shadow as it meets the ribcage. Keep its
        # visibility as a receiver separate from that falloff.
        shadow, shade = shadow_pass(st, ids, fade)
        for box, old, depth, side in patches:
            m = (ids[box] == side) & (depth > -73) & (fade[box] > 0.001)
            amount = fade[box][m, None]
            if side < 0:
                amount = join(amount, depth, ids[box], m, st.scale)
                fade[box][ids[box] == -1] = 0
                fade[box][m] = amount[:, 0]
            else:
                # Where the far deltoid rolls across the original portrait,
                # the painted silhouette is now inside the arm. Keep one
                # continuous rim. Weight by distance to *both* silhouettes
                # so the seam on the inward side of the cap disappears too.
                chest = (
                    cv.distanceTransform(np.uint8(depth > -73), cv.DIST_L2, 5)[m]
                    / st.scale
                )
                shoulder = (
                    cv.distanceTransform(np.uint8(ids[box] == side), cv.DIST_L2, 5)[m]
                    / st.scale
                )
                interior = ease(1.8, 20.0, chest)
                cover = ease(-0.8, 9.0, shoulder)
                amount *= amount * (1 - (1 - interior) * cover)[:, None]
            st.frame[box][m] += amount * (old[m] - st.frame[box][m])
        contact(st.frame, st.depth, ids, shadow, shade, fade)
        prev = self.history(
            c.t - np.linspace(0, 0.265 + 0.166 * max(c.wave, pair[0].flourish), 24)
        ).astype("f")
        for i, h in enumerate(pair):
            manicure(st, h, c)
            trace(st, h, c, prev[:, i])
        self.light.trace(st, c)
        return pair
