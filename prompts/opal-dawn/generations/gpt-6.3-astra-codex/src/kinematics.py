"""Periodic inverse kinematics for a natural forearm turn and two-axis wrist.
All lengths are in the portrait's study units. The local hand frame is built from
the humerus, forearm and palm, so a wrist cannot roll independently of the radius.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize

from cues import BEAT, Cue
from pose import Pose

UPPER, LOWER = 318.0, 295.0
N = 256
# Swing of the elbow, axial rotation, wrist flexion/extension, radial/ulnar deviation
LIMITS = np.deg2rad([[-65, 106], [-75, 75], [-44, 46], [-19, 14]])


WRIST_RANGE = np.array([52.0, 48.0, 104.0])
BOUNDS = np.vstack([LIMITS, np.tile([-1.5, 1.5], (3, 1))])


def norm(v):
    return np.sqrt(np.sum(v * v, axis=-1, keepdims=True))


def unit(v):
    return v / np.maximum(norm(v), 1e-7)


def dot(a, b):
    return np.sum(a * b, axis=-1, keepdims=True)


def swivel_basis(s, w, side, b):
    delta = w - s
    length = np.minimum(norm(delta), UPPER + LOWER - 4)
    heading = unit(delta)
    end = s + length * heading
    dist = (UPPER * UPPER - LOWER * LOWER + length * length) / (2 * length)
    center = s + dist * heading
    radius = np.sqrt(UPPER * UPPER - dist * dist)
    a = b * np.pi * 0.25
    pole = np.stack(
        (side * (1.06 + 0.10 * np.cos(a)), 1 + 0.29 * np.sin(a + side), -0.145 + 0 * a),
        axis=-1,
    )
    ortho = unit(pole - dot(pole, heading) * heading)
    cross = np.cross(heading, ortho) * side
    return end, center, ortho * radius, cross * radius


def fk(s, basis, act, sign):
    w, ctr, ringx, ringy = basis
    cs, sn = np.cos(act), np.sin(act)
    e = ctr + ringx * cs[..., 0:1] + ringy * sn[..., 0:1]
    fwd = (w - e) / LOWER
    upstream = s - e
    radial = unit(upstream - fwd * dot(fwd, upstream))
    outer = sign * np.cross(fwd, radial)
    across = radial * cs[..., 1:2] + outer * sn[..., 1:2]
    back = outer * cs[..., 1:2] - radial * sn[..., 1:2]
    extended = fwd * cs[..., 2:3] + back * sn[..., 2:3]
    surface = back * cs[..., 2:3] - fwd * sn[..., 2:3]
    aim = extended * cs[..., 3:4] + across * sn[..., 3:4]
    side = across * cs[..., 3:4] - extended * sn[..., 3:4]
    return e, w, aim, side, surface


def solve(sign):
    from gestures import wrist_target

    b = np.arange(N) * 32 / N
    cues = [Cue(t * BEAT) for t in b]
    s = np.stack([Pose(c).shoulder(sign) for c in cues]).astype("d")
    targets = [wrist_target(c, sign) for c in cues]
    wrist = np.array([o[0] for o in targets], dtype="d")
    desired = np.array([o[1] for o in targets], dtype="d")
    spin = np.array([o[2] for o in targets], dtype="d")
    side0 = unit(np.cross([0, 0, 1], desired))
    face0 = np.cross(desired, side0)
    dorsal = face0 * np.cos(spin[:, None]) - side0 * np.sin(spin[:, None])
    start = np.exp(-((np.minimum(b, 32 - b) / 1.25) ** 2))
    elbow0 = np.array([154, 763] if sign < 0 else [838, 777])
    # Compliance in depth lets a hand approach the camera without an elbow
    # flip. Screen-space costs keep the arm silhouette legible throughout.
    guide = np.column_stack(
        (
            np.full(N, 134 if sign < 0 else 845),
            np.minimum(wrist[:, 1] + 241, np.minimum(830, 569 + 0.31 * wrist[:, 1])),
        )
    )

    def cost(a):
        offset = a[..., 4:] * WRIST_RANGE
        basis = swivel_basis(s, wrist + offset, sign, b)
        e, w, d, _u, v = fk(s, basis, a[..., :4], sign)
        projected = (w - e)[..., :2]
        angle = dot(unit(projected), unit(d[..., :2]))[..., 0]
        bend = 15 * np.maximum(0, 0.81 - angle) ** 2
        elbow = np.sum(((e[..., :2] - guide) / [134, 89]) ** 2, axis=-1)
        hand = np.sum(a[..., 4:] ** 2, axis=-1)
        back = np.maximum(0, 235 - w[..., 2]) ** 2
        reach = np.maximum(0, norm(wrist + offset - s)[..., 0] - 579) ** 2
        raised = np.maximum(0, 0.315 - v[..., 2]) ** 2
        projection = np.maximum(0, abs(d[..., 2]) - 0.66) ** 2
        screen = np.sum((d[..., :2] - desired[:, :2]) ** 2, axis=-1)
        pitch = (d[..., 2] - desired[:, 2]) ** 2
        show = np.sum((v - dorsal) ** 2, axis=-1)
        rest = (
            0.41 * a[..., 0] ** 2
            + 0.047 * a[..., 1] ** 2
            + 0.134 * a[..., 2] ** 2
            + 0.38 * a[..., 3] ** 2
        )
        match = np.sum(((e[..., :2] - elbow0) / 87) ** 2, axis=-1)
        safe = np.maximum(0, 64 - e[..., 0]) ** 2 + np.maximum(0, e[..., 0] - 874) ** 2
        # Keep the distal part of the upper arm beside the silhouette.
        # Use depth as a second safeguard for the hand passing her hair.
        outside = (
            np.maximum(0, e[..., 0] - 255)
            if sign < 0
            else np.maximum(0, 810 - e[..., 0])
        ) ** 2
        visible = np.maximum(0, (95 if sign < 0 else 146) - e[..., 2]) ** 2
        # The fingers pass near the lens. Allow perspective overlap with the
        # shoulders while keeping the palm in front of the body on inward sweeps.
        center = w + d * 65
        room = (
            np.maximum(0, 71 - center[..., 0]) ** 2
            + np.maximum(0, center[..., 0] - 870) ** 2
        )
        room += np.maximum(0, 39 - center[..., 1]) ** 2
        short = np.maximum(0, 174.0 - np.linalg.norm((w - e)[..., :2], axis=-1)) ** 2
        return (
            (1 + 0.72 * start) * (2.15 * screen + 1.69 * pitch)
            + (0.68 + 0.59 * start) * show
            + rest
            + 0.66 * start * match
            + 0.00088 * short
            + 0.00101 * safe
            + 0.00061 * room
            + 0.00165 * outside
            + 0.00047 * visible
            + 0.83 * elbow
            + 1.06 * hand
            + 0.00041 * back
            + 0.001 * reach
            + bend
            + 4 * raised
            + 5 * projection
        )

    # Finite differences of the frame terms can be evaluated simultaneously
    # because only the explicit cyclic acceleration penalties couple samples.
    eps = 0.00005
    perturb = np.eye(7)[:, None, :] * eps
    vpen = np.array([8.6, 6.8, 5.2, 7.0, 4.0, 4.0, 2.8])
    apen = np.array([77.0, 51.0, 51.0, 52.0, 43.0, 43.0, 39.0])

    def fun(x):
        a = x.reshape(N, 7)
        z = cost(a)
        dif = (cost(a[None] + perturb) - cost(a[None] - perturb)).T / (2 * eps)
        diff = a - np.roll(a, 1, axis=0)
        accel = diff - np.roll(diff, -1, axis=0)
        score = z.sum() + np.sum(vpen * diff * diff + apen * accel * accel)
        grad = (
            dif
            + 2 * vpen * accel
            + 2
            * apen
            * (2 * accel - np.roll(accel, -1, axis=0) - np.roll(accel, 1, axis=0))
        )
        return score, grad.ravel()

    seed = np.zeros((N, 7))
    seed[:, 1] = 0.39 + 0.42 * np.sin(2 * np.pi * b / 8 + sign * 0.5)
    if sign > 0:
        seed[:, 0] = -0.85 * start
        seed[:, 1] += 0.37 * start
    else:
        seed[:, 1] += 0.7 * start
    result = minimize(
        fun,
        seed.ravel(),
        method="L-BFGS-B",
        jac=True,
        bounds=np.tile(BOUNDS, (N, 1)),
        options={"maxiter": 550, "ftol": 1e-11, "maxcor": 14},
    )
    a = result.x.reshape(N, 7)
    if not np.isfinite(a).all():
        raise ArithmeticError("Invalid hand choreography")
    return a


def save(path):
    left, right = solve(-1), solve(1)
    np.savez(path, left=left, right=right)


@lru_cache(maxsize=1)
def curves():
    from pathlib import Path

    path = Path(__file__).resolve().parent / "motion_table.py"
    if path.is_file():
        from motion_table import LEFT_HAND, RIGHT_HAND

        src = [np.array(LEFT_HAND), np.array(RIGHT_HAND)]
    else:
        src = [solve(-1), solve(1)]
    return [
        CubicSpline(
            np.linspace(0, 32, N + 1), np.vstack((q, q[:1])), axis=0, bc_type="periodic"
        )
        for q in src
    ]


def drive(shoulder, wrist, c, sign):
    from gestures import home_pose

    opening = np.deg2rad(
        [24.82, 75.0, -44.0, -7.26] if sign < 0 else [-49.42, 41.63, 16.19, -17.0]
    )
    channels = curves()[int(sign > 0)](c.b)
    wrist = wrist + WRIST_RANGE * channels[4:] * (1 - home_pose(c.b))
    basis = swivel_basis(shoulder, wrist, sign, c.b)
    a = np.clip(channels[:4], LIMITS[:, 0], LIMITS[:, 1])
    a += home_pose(c.b) * (opening - a)
    return a, tuple(p.astype("f") for p in fk(shoulder, basis, a, sign))


if __name__ == "__main__":
    from pathlib import Path

    dest = Path(__file__).with_name("motion_table.py")
    with dest.open("w", encoding="utf8") as out:
        out.write(
            '"""Periodic joint solutions baked by kinematics.py. Values in radians."""\n'
        )
        for name, side in [("LEFT_HAND", -1), ("RIGHT_HAND", 1)]:
            y = solve(side)
            print(
                name,
                np.round(
                    np.rad2deg(np.stack([y[:, :4].min(axis=0), y[:, :4].max(axis=0)])),
                    2,
                ),
                flush=True,
            )
            out.write(name + " = (\n")
            for row in y:
                out.write("    (" + ", ".join(f"{k:.7f}" for k in row) + "),\n")
            out.write(")\n")
